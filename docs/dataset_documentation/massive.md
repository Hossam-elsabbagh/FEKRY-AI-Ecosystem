# MASSIVE 1.0

[Publisher source](https://github.com/alexa/massive) and [local release inspection](../../experiments/results/massive_statistics.json).

The ar-SA locale is Arabic (Saudi Arabia locale) and does not establish Egyptian dialect coverage. The original id, partition, scenario, intent, utt and annot_utt fields remain in the raw data. Slot tags in annot_utt are source labels and need adjudication against FEKRY entities. Review the [preliminary mapping](../../configs/massive_intent_mapping.json) before using any candidate labels with FEKRY. Split by translation group using source IDs if deriving new experiments.
