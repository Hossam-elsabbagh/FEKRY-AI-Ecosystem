# Test execution and coverage

89 passed of 89 collected. 0 failures, 0 errors and 0 skips.

- contracts passed: 9
- data passed: 39
- models passed: 1
- poc passed: 28
- routing passed: 12

Measured core line coverage was **81.64%** for the router/CLI, store, gateway and connector modules. Optional CLI and model-loading paths were outside the pytest coverage run. The separate CLI smoke ran the normal entry point in distinct Python processes.

[Coverage XML](../results/coverage.xml) · [JUnit](../results/junit.xml) · [Test cases](../results/test_cases.csv) · [Execution log](../results/execution.log)
