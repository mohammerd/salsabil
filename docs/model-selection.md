# Model selection for Salsabil

## Selected post-training model

**Primary choice: Thinking Machines Lab Inkling 2 Small**

```text
thinkingmachines/Inkling-2-Small
```

Tinker lists it as a 594B total / approximately 17B active Mixture-of-Experts model. It is the Inkling 2 checkpoint selected for Salsabil's first post-training experiment. This is not a dense 594B model; LoRA updates an adapter rather than all base-model parameters.

## Tinker configuration

- 64K training configuration for the first experiment.
- Published training rate: USD 1.50 per million training tokens; verify the current catalogue before a paid run.
- LoRA rank 32.
- Tinker Cookbook model-specific renderer and tokenizer.
- Explicit reasoning effort 0.9 for training and inference/evaluation.
- Cookbook `conversation_to_datum` with `TrainOnWhat.LAST_ASSISTANT_MESSAGE`.
- Model-specific learning rate from Tinker's `get_lr(MODEL_ID)`.

The training script defaults to a no-spend dry run. The first paid pilot uses a local estimated-cost ceiling of USD 50. That is not a hard billing cap set by Tinker.

## Why this choice

Salsabil needs long-horizon project reasoning, structured work decomposition, context synthesis and tool proposals. Inkling 2 Small is our primary experiment, not a proven winner. We will compare its unmodified checkpoint against the fine-tuned adapter on the same reviewed, frozen SalsabilBench test set.

## Training sequence

1. Generate and review original SalsabilOpsBench scenarios.
2. Create group-disjoint train, validation and test splits.
3. Benchmark the base checkpoint with the exact renderer and effort setting.
4. Run a small, one-epoch SFT pilot.
5. Compare adapter and base model on validation and frozen test data.
6. Inspect task-level failures, evidence grounding, action-approval behavior, latency and token charges.
7. Scale only if measurable improvements justify the additional spend.

No paid training has started.
