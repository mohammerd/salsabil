# Model selection for Salsabil

## Selected post-training model

**Primary choice: Thinking Machines Lab Inkling 2 Small**

```text
thinkingmachines/Inkling-2-Small
```

Tinker lists it as a 594B total / 17B active Mixture-of-Experts model with image input. It is the Inkling 2 model selected for Salsabil's first large-model post-training experiment. This is not a dense 594B model and LoRA does not update all base-model parameters.

## Tinker configuration

- 64K training configuration; sample context up to 1M tokens.
- Published training rate: USD 1.50 per million training tokens.
- Published sampling rate: USD 1.00 per million sampled tokens.
- LoRA rank 32.
- Inkling `tml_v0` renderer and Inkling-specific tokenizer.
- Reasoning effort 0.9 for the first SFT experiment; same effort in training and evaluation.
- Model-specific learning rate from Tinker's `get_lr(MODEL_ID)`.

Tinker prices are per million tokens and can change. Verify the live model catalogue immediately before every paid run.

## Why this choice

Salsabil needs long-horizon project reasoning, structured work decomposition, context synthesis and tool proposals. Inkling 2 Small is an appropriate primary experiment, but model size is not proof that it is best for our domain. We will compare its base checkpoint and fine-tuned adapter on the same frozen SalsabilBench scenarios.

## Training sequence

1. Establish a base-model benchmark on reviewed SalsabilOpsBench examples.
2. Run a small, one-epoch SFT pilot on a group-disjoint reviewed subset.
3. Compare the adapter with the base model on validation and frozen test data.
4. Inspect task-level failures, evidence grounding, action-approval behavior, latency and token charges.
5. Scale only where improvements are measurable.

The first paid pilot uses an estimated-cost ceiling of USD 50. This is an application-side planning guard, not a hard billing cap set by Tinker. No credits are spent by the dry-run path.

## Alternatives

Keep Inkling 2 Mini and other supported Tinker models as cost/quality comparisons. Do not change the production model or start another training job just because a new checkpoint is listed.
