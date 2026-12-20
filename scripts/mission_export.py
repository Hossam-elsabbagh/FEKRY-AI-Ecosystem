"""Export the fitted linear head and verify ONNX probability parity on CPU."""

import hashlib

import joblib
import numpy as np
import onnx
import onnxruntime as ort
from onnx import TensorProto, helper, numpy_helper
from onnxruntime.quantization import QuantType, quantize_dynamic

from ml.decision_models.text_baseline import dataset, inputs
from scripts.common import CACHE, write
from scripts.mission_sources import REPORTS


def export(seed):
    workspace = CACHE / "dataset-mission"
    bundle = joblib.load(workspace / "decision-baseline.joblib")
    if bundle["seed"] != seed:
        raise ValueError("Train a baseline with the requested seed first")
    pipeline = bundle["model"]
    vectorizer, classifier = (stage for _, stage in pipeline.steps)
    coefficients = classifier.coef_.T.astype("float32")
    intercept = classifier.intercept_.astype("float32")
    graph = helper.make_graph(
        [
            helper.make_node("MatMul", ["tfidf", "coefficients"], ["raw"]),
            helper.make_node("Add", ["raw", "intercept"], ["scores"]),
            helper.make_node("Softmax", ["scores"], ["probabilities"], axis=1),
        ],
        "fekry_intent_head",
        [helper.make_tensor_value_info("tfidf", TensorProto.FLOAT, [None, coefficients.shape[0]])],
        [
            helper.make_tensor_value_info(
                "probabilities", TensorProto.FLOAT, [None, coefficients.shape[1]]
            )
        ],
        [
            numpy_helper.from_array(coefficients, "coefficients"),
            numpy_helper.from_array(intercept, "intercept"),
        ],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
    onnx.checker.check_model(model)
    encoded = model.SerializeToString()
    session = ort.InferenceSession(encoded, providers=["CPUExecutionProvider"])
    test_x, _ = inputs(dataset(seed)["test"][:128])
    features = vectorizer.transform(test_x).toarray().astype("float32")
    predicted = session.run(None, {"tfidf": features})[0]
    expected = pipeline.predict_proba(test_x)
    max_gap = float(np.max(np.abs(predicted - expected)))
    identical = bool(np.array_equal(predicted.argmax(axis=1), expected.argmax(axis=1)))
    if max_gap > 1e-5 or not identical:
        raise ValueError("ONNX parity threshold failed; no new model published")
    destination = workspace / "intent-head.onnx"
    part = destination.with_suffix(".part")
    part.write_bytes(encoded)
    write(
        workspace / "intent-vectorizer.json",
        {
            "analyzer": vectorizer.analyzer,
            "ngram_range": vectorizer.ngram_range,
            "lowercase": vectorizer.lowercase,
            "normalization": vectorizer.norm,
            "vocabulary": {term: int(index) for term, index in vectorizer.vocabulary_.items()},
            "idf": vectorizer.idf_.tolist(),
            "classes": classifier.classes_.tolist(),
            "confidence_threshold": bundle["threshold"],
        },
    )
    part.replace(destination)
    result = {
        "model_bytes": len(encoded),
        "sha256": hashlib.sha256(encoded).hexdigest(),
        "feature_count": int(coefficients.shape[0]),
        "examples": len(test_x),
        "identical_top_label": identical,
        "max_probability_gap": max_gap,
        "scope": "Desktop ONNX Runtime CPU. TF-IDF features are computed separately.",
    }
    quantized = workspace / "intent-head.int8.part"
    quantize_dynamic(
        str(destination),
        str(quantized),
        op_types_to_quantize=["MatMul"],
        weight_type=QuantType.QInt8,
    )
    with quantized.open("rb") as stream:
        quantized_session = ort.InferenceSession(stream.read(), providers=["CPUExecutionProvider"])
    compressed = quantized_session.run(None, {"tfidf": features})[0]
    same_labels = bool(np.array_equal(compressed.argmax(axis=1), expected.argmax(axis=1)))
    int8_gap = float(np.max(np.abs(compressed - expected)))
    passes = same_labels and int8_gap <= 0.025
    result["int8"] = {
        "model_bytes": quantized.stat().st_size,
        "identical_top_label": same_labels,
        "max_probability_gap": int8_gap,
        "published": passes,
    }
    if passes:
        quantized.replace(workspace / "intent-head.int8.onnx")
    else:
        quantized.unlink()
    write(REPORTS / "onnx_parity.json", result)
    return result
