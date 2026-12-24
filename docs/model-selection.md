# Large-model selection for Salsabil

## Recommendation

Run a controlled bake-off between:

1. **Primary fine-tuning checkpoint: [Gemma 4 31B IT](https://huggingface.co/google/gemma-4-31B-it)** — dense 30.7B model, Apache-2.0, 256K context and an official QLoRA recipe. Google's tuning guidance estimates roughly 18–22 GB of VRAM for its 31B QLoRA setup at 2K sequence length, making a 24 GB accelerator a plausible starting point for the documented configuration. We still need a Salsabil-specific dry run.
2. **Comparison candidate: [Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B)** — dense 27B model, Apache-2.0, native 262K context extendable to 1M, vision/video input, and model-card support for Transformers, vLLM and SGLang. Benchmark it first; do not assume the Gemma-specific training recipe applies to it.

Also compare **Gemma 4 26B A4B** as an inference-cost candidate. It has 26B total parameters but approximately 3.8B active parameters per token. Do not mistake that for a 4B model in memory: all experts must still be available. Fine-tuning its routed experts also needs a different recipe and careful router handling.

## Why not choose by parameter count?

Salsabil's work is structured extraction, temporal updates, evidence grounding, prioritisation and permission-aware tool proposals. We care about held-out task accuracy, evidence attribution, date/time correctness, schema validity, abstention, latency and cost. A larger model that scores worse on these tasks is not the better Salsabil model.

## Initial experiment

- Benchmark both 27B/31B candidates with the same SalsabilBench examples, prompts, tool schemas and inference settings.
- Start Gemma 4 31B IT with QLoRA SFT only after at least 1,000 reviewed training examples and 100+ reviewed hold-out examples are available.
- Use 2K sequence length for the initial hardware test; increase context only with measured memory headroom. For this domain/tool-use task, Google's current guide suggests LoRA rank 32 with alpha 32 or 64.
- Keep a frozen test split and compare each adapter to its own unmodified base model.
- Add DPO only after collecting consistent, reviewed chosen/rejected examples.
- Do not train from private Gmail or calendar data by default.

## Hardware notes

The official Gemma 4 QLoRA guide estimates about 18–22 GB VRAM for a 31B model with 4-bit NF4, 16-bit compute and a 2K context configuration. That is a lower-bound planning reference, not a guarantee across GPU models, drivers, versions, batch sizes or kernels. We should target a 24 GB accelerator for the first controlled test and prefer 48 GB or more for experimentation headroom. Full-weight 31B fine-tuning is a different class of workload and is not the current plan.

## Training is not pretraining

We are adapting a released, licensed instruction-tuned checkpoint with a small LoRA adapter. We are not training a 30B foundation model from random initialisation. The adapter remains separate until benchmark gains, regression tests, licensing and deployment memory are verified.
