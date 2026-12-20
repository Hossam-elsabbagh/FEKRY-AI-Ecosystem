from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from poc.arabizi import lexicon, normalize_arabizi, partition
from poc.connectors import MockConnector
from poc.gateway import Gateway, Session
from poc.poc import Assistant, understand
from poc.store import Store

CONNECTED = frozenset({"gmail", "calendar"})
AUTHORIZED = Session(frozenset({"gmail.send", "calendar.read", "calendar.write"}), CONNECTED)


def test_arabizi_baseline_preserves_digits_and_groups():
    rows = [
        {"group_id": f"g{number}", "text": "fakarny 7", "normalized_text": "فكرني ٧"}
        for number in range(6)
        for _ in range(2)
    ]
    train, test = partition(rows)
    assert train and test
    assert {row["group_id"] for row in train}.isdisjoint(row["group_id"] for row in test)
    assert normalize_arabizi("FAKARNY 7 Linux", lexicon(train)) == "فكرني 7 Linux"


EMAIL = {
    "recipient_email": "qa@example.invalid",
    "email_subject": "Review",
    "email_body": "Synthetic fixture",
}


@pytest.fixture
def desktop(tmp_path):
    with Store(tmp_path / "tasks.sqlite") as store:
        connector = MockConnector()
        gateway = Gateway(store, {"gmail": connector, "calendar": connector})
        yield store, gateway, connector, Assistant(store, gateway)


def proposal(gateway, intent="request_send_email", payload=None):
    return gateway.propose([(intent, EMAIL.copy() if payload is None else payload)])[0]


@pytest.mark.parametrize(
    ("command", "expected", "route"),
    [
        ("add task review slides", "create_task", "rule_based"),
        ("ضيف مهمة مراجعة", "create_task", "rule_based"),
        ("ضيف task review slides", "create_task", "rule_based"),
        ("deef mohema review slides", "create_task", "rule_based"),
        ("fakarny study 2026-12-19 elsa3a 08:00", "set_reminder", "rule_based"),
        ("اعمل meeting Research 2026-12-20 الساعة 12:00", "create_event", "rule_based"),
        ("check calendar tomorrow", "check_availability", "rule_based"),
        ("study plan for signals", "generate_study_plan", "specialized_planner"),
        ("draft email Progress | Hello", "draft_email", "specialized_drafter"),
        ("send email to qa@example.invalid | Review | Hello", "request_send_email", "rule_based"),
        ("افتكر language=ar", "save_preference", "rule_based"),
        ("launch rocket", None, "unsupported"),
    ],
)
def test_expected_intents(command, expected, route):
    observed_route, observed_intent, _ = understand(command)
    assert (observed_intent, observed_route) == (expected, route)


def test_model_paths_never_construct_executable_payload(desktop):
    store, gateway, _, _ = desktop
    calls = []

    def fallback(text):
        calls.append(text)
        return "request_send_email"

    assistant = Assistant(store, gateway, lambda _: ("create_task", 0.2), fallback)
    assert assistant.submit("add task demo")["routes"] == ["rule_based"]
    assert calls == []
    result = assistant.submit("go ahead with it")
    assert result["status"] == "clarification"
    assert result["suggested_intent"] == "request_send_email"
    assert "actions" not in result
    assert calls == ["go ahead with it"]
    high = Assistant(store, gateway, lambda _: ("create_task", 0.9), fallback)
    assert high.submit("go ahead with it")["route"] == "classifier_clarification"
    assert len(calls) == 1


def test_task_reopens_edits_completes_and_deletes(tmp_path):
    path = tmp_path / "persistence.sqlite"
    with Store(path) as store:
        gateway = Gateway(store)
        action = proposal(gateway, "create_task", {"task_title": "review data"})
        task = gateway.execute(action["action_id"])["detail"]
    assert path.is_file() and path.stat().st_size > 0
    with Store(path) as store:
        gateway = Gateway(store)
        assistant = Assistant(store, gateway)
        listed = proposal(gateway, "list_tasks", {})
        assert gateway.execute(listed["action_id"])["detail"]["tasks"] == [
            {"id": task["task_id"], "title": "review data", "completed": 0}
        ]
        assert gateway.execute(action["action_id"])["status"] == "duplicate"
        edited = assistant.submit("rename it to review audited data")["actions"][0]
        assert gateway.execute(edited["action_id"])["status"] == "succeeded"
        completed = assistant.submit("complete it")["actions"][0]
        assert gateway.execute(completed["action_id"])["status"] == "succeeded"
        row = dict(store.db.execute("SELECT * FROM tasks").fetchone())
        assert row == {"id": task["task_id"], "title": "review audited data", "completed": 1}
        removal = assistant.submit("delete task review audited data")["actions"][0]
        assert gateway.execute(removal["action_id"])["status"] == "confirmation_required"
        gateway.approve(removal["action_id"], 1)
        assert gateway.execute(removal["action_id"])["status"] == "succeeded"
        assert store.db.execute("SELECT count(*) FROM tasks").fetchone()[0] == 0


def test_local_state_rolls_back_and_offline_reminder_persists(tmp_path):
    path = tmp_path / "state.sqlite"
    with Store(path) as store:
        gateway = Gateway(store)
        with pytest.raises(RuntimeError, match="abort"), store.transaction():
            store.local("create_task", {"task_title": "rolled back"})
            raise RuntimeError("abort")
        assistant = Assistant(store, gateway)
        action = assistant.submit("فكرني مذاكرة 2026-12-19")["actions"][0]
        assert (
            gateway.execute(action["action_id"], Session(online=False))["status"] == "clarification"
        )
        revised = assistant.submit("خليها 7:30")["actions"][0]
        assert revised["parameters"]["time_expression"] == "07:30"
        assert gateway.execute(revised["action_id"], Session(online=False))["status"] == "succeeded"
    with Store(path) as store:
        assert store.db.execute("SELECT count(*) FROM tasks").fetchone()[0] == 0
        assert tuple(store.db.execute("SELECT title,date,time FROM reminders").fetchone()) == (
            "مذاكرة",
            "2026-12-19",
            "07:30",
        )


def test_memory_consent_and_disabled_state(desktop):
    store, gateway, _, assistant = desktop
    save = assistant.submit("remember language=ar")["actions"][0]
    assert gateway.execute(save["action_id"])["status"] == "succeeded"
    disable = assistant.submit("disable memory")["actions"][0]
    assert gateway.execute(disable["action_id"])["status"] == "confirmation_required"
    gateway.approve(disable["action_id"], 1)
    assert gateway.execute(disable["action_id"])["detail"]["memory_disabled"]
    assert store.db.execute("SELECT count(*) FROM preferences").fetchone()[0] == 0
    another = assistant.submit("remember language=en")["actions"][0]
    assert gateway.execute(another["action_id"])["detail"] == "memory_disabled"


@pytest.mark.parametrize(
    ("session", "expected"),
    [
        (Session(frozenset(), CONNECTED), "permission_denied"),
        (Session(frozenset({"gmail.send"}), frozenset()), "disconnected"),
        (Session(frozenset({"gmail.send"}), CONNECTED, False), "offline"),
        (AUTHORIZED, "confirmation_required"),
    ],
)
def test_gate_conditions_never_invoke_connector(desktop, session, expected):
    _, gateway, connector, _ = desktop
    action = proposal(gateway)
    assert gateway.execute(action["action_id"], session)["status"] == expected
    assert connector.calls == connector.attempts == []


def test_material_change_cancellation_and_duplicate(desktop):
    _, gateway, connector, assistant = desktop
    action = proposal(gateway)
    aid = action["action_id"]
    gateway.approve(aid, 1)
    revision = gateway.revise(aid, 1, {"email_body": "New fixture"})
    with pytest.raises(ValueError, match="stale"):
        gateway.approve(aid, 1)
    assert gateway.execute(aid, AUTHORIZED)["status"] == "confirmation_required"
    assert connector.calls == []
    gateway.approve(aid, revision["revision"])
    assert gateway.execute(aid, AUTHORIZED)["status"] == "succeeded"
    assert gateway.execute(aid, AUTHORIZED)["status"] == "duplicate"
    assert len(connector.attempts) == len(connector.calls) == 1
    assert connector.calls[0]["parameters"]["email_body"] == "New fixture"
    pending = assistant.submit("create event test 2026-12-19 17:00")["actions"][0]
    assert assistant.submit("cancel")["status"] == "cancelled"
    assert gateway.execute(pending["action_id"], AUTHORIZED)["status"] == "cancelled"
    assert len(connector.calls) == 1


def test_email_body_is_kept_as_data_in_compound_request(desktop):
    _, gateway, connector, assistant = desktop
    plan = assistant.submit(
        "add task Prepare and then send email to qa@example.invalid | Review | Look and then add task Hidden!"
    )["actions"]
    assert [action["intent"] for action in plan] == ["create_task", "request_send_email"]
    first, second = (action["action_id"] for action in plan)
    assert gateway.execute(first)["status"] == "succeeded"
    gateway.approve(second, 1)
    assert gateway.execute(second, AUTHORIZED)["status"] == "succeeded"
    assert connector.calls[0]["parameters"]["email_body"] == "Look and then add task Hidden!"


def test_definitive_provider_rejection_is_terminal(desktop):
    _, gateway, connector, _ = desktop
    aid = proposal(gateway)["action_id"]
    gateway.approve(aid, 1)
    connector.failure = "rejected"
    assert gateway.execute(aid, AUTHORIZED)["status"] == "failed"
    connector.failure = None
    assert gateway.execute(aid, AUTHORIZED)["status"] == "failed"
    assert len(connector.calls) == 1


def test_invalid_parameters_and_read_scope(desktop):
    _, gateway, connector, _ = desktop
    invalid = proposal(gateway, payload={**EMAIL, "recipient_email": "invalid"})
    gateway.approve(invalid["action_id"], 1)
    assert gateway.execute(invalid["action_id"], AUTHORIZED)["status"] == "clarification"
    event = proposal(
        gateway,
        "create_event",
        {"event_title": "review", "date_expression": "2026-02-30", "time_expression": "12:00"},
    )
    assert gateway.execute(event["action_id"], AUTHORIZED)["status"] == "clarification"
    unknown = proposal(gateway, "unknown", {})
    assert gateway.execute(unknown["action_id"])["status"] == "blocked"
    no_right = Session(frozenset({"calendar.write"}), CONNECTED)
    calendar = proposal(gateway, "check_availability", {"availability_period": "tomorrow"})
    assert gateway.execute(calendar["action_id"], no_right)["status"] == "permission_denied"
    assert connector.calls == []
    assert gateway.execute(calendar["action_id"], AUTHORIZED)["detail"] == {
        "mode": "mock",
        "busy": [],
    }
    reschedule = proposal(
        gateway,
        "reschedule_event",
        {"reference": "mock-event", "date_expression": "2026-12-19", "time_expression": "10:00"},
    )
    assert gateway.execute(reschedule["action_id"], AUTHORIZED)["status"] == "confirmation_required"
    gateway.approve(reschedule["action_id"], 1)
    assert gateway.execute(reschedule["action_id"], AUTHORIZED)["status"] == "succeeded"
    assert [call["intent"] for call in connector.calls] == [
        "check_availability",
        "reschedule_event",
    ]


def test_retry_only_after_proven_pre_dispatch_failure(desktop):
    _, gateway, connector, _ = desktop
    aid = proposal(gateway)["action_id"]
    gateway.approve(aid, 1)
    connector.failure = "before_dispatch"
    assert gateway.execute(aid, AUTHORIZED)["status"] == "retryable"
    assert len(connector.attempts) == 1 and not connector.calls
    connector.failure = "unknown"
    assert gateway.execute(aid, AUTHORIZED)["status"] == "unknown"
    connector.failure = None
    assert gateway.execute(aid, AUTHORIZED)["status"] == "unknown"
    assert len(connector.attempts) == 2 and len(connector.calls) == 1


def test_compound_plan_dependencies_and_partial_completion(desktop):
    store, gateway, connector, assistant = desktop
    plan = assistant.submit("add task evidence and then complete it")["actions"]
    first, second = [a["action_id"] for a in plan]
    assert gateway.execute(second)["status"] == "dependency_pending"
    assert gateway.execute_plan([first, second])["status"] == "succeeded"
    assert store.db.execute("SELECT completed FROM tasks").fetchone()[0] == 1
    plan = assistant.submit(
        "add task local and then send email to qa@example.invalid | Review | Hello"
    )["actions"]
    ids = [a["action_id"] for a in plan]
    assert gateway.execute_plan(ids, AUTHORIZED)["status"] == "partial"
    assert connector.calls == []
    gateway.approve(ids[1], 1)
    assert gateway.execute_plan(ids, AUTHORIZED)["status"] == "succeeded"
    assert store.db.execute("SELECT count(*) FROM tasks").fetchone()[0] == 2
    assert len(connector.calls) == 1


def test_external_claim_serializes_concurrent_execution_across_connections(tmp_path):
    path = tmp_path / "concurrency.sqlite"
    entered, release = Event(), Event()

    class BlockingConnector(MockConnector):
        def execute(self, intent, payload, *, operation_id):
            entered.set()
            if not release.wait(5):
                raise RuntimeError("test did not release connector")
            return super().execute(intent, payload, operation_id=operation_id)

    connector = BlockingConnector()
    with Store(path) as store:
        gateway = Gateway(store, {"gmail": connector})
        aid = proposal(gateway)["action_id"]
        gateway.approve(aid, 1)

        def run_other_connection():
            with Store(path) as other_store:
                return Gateway(other_store, {"gmail": connector}).execute(aid, AUTHORIZED)

        with ThreadPoolExecutor(max_workers=1) as pool:
            job = pool.submit(run_other_connection)
            try:
                assert entered.wait(5)
                assert gateway.execute(aid, AUTHORIZED)["status"] == "unknown"
            finally:
                release.set()
            assert job.result()["status"] == "succeeded"
    with Store(path) as reopened:
        assert (
            Gateway(reopened, {"gmail": connector}).execute(aid, AUTHORIZED)["status"]
            == "duplicate"
        )
    assert len(connector.calls) == 1
