# Evaluation artifacts and their limits

The saved comparison CSV has 30 rows: 1 baseline normalized exact match and 26 adapter exact matches. All 30 rows on each side are marked parse valid. These flags agree with the summary JSON after rounding.

The artifact mean timings are 1,596.1 ms for the baseline and 2,824.69 ms for the adapter. They describe the original recorded run; hardware, warmup and measurement methodology were not exported. They are not new portfolio benchmarks.

The adapter configuration names Qwen/Qwen2.5-1.5B-Instruct, LoRA rank 16, alpha 32, dropout 0.05 and seven attention/MLP projection targets. A LoRA adapter does not prove that training used 4-bit quantization. The training notebook, data split, exact normalization procedure, dataset licensing and complete training settings were not supplied.

The CSV exposes references and saved predictions for inspection. Recounting stored flags checks consistency; it does not independently reproduce the model run or establish execution accuracy. No live base-model generation was run during this portfolio pass. Existing unit tests use controlled test doubles for model behavior, while real SQL parsing and demo-database execution are exercised.

The 73,911,112-byte safetensors adapter is retained unchanged. It is below GitHub's per-file hard limit, so this preparation did not require LFS. The base model is downloaded separately by the original loader.
