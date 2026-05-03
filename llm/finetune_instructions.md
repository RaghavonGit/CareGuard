# Fine-Tuning CareGuard v1

Step-by-step guide to fine-tune `llama3.2:3b` on `care_plans.jsonl`
and register it as `careguard-v1` in Ollama.

---

## Prerequisites

- NVIDIA GPU with 8 GB+ VRAM
- Ollama installed and running (`ollama serve`)
- `llama3.2:3b` pulled (`ollama pull llama3.2:3b`)
- `cgenv` conda environment active

---

## Step 1 — Install unsloth

```bash
conda activate cgenv

# Windows + CUDA 12.x (adjust cu121 → cu118 for older drivers)
pip install "unsloth[colab-new] @ git+https://github.com/unslothai/unsloth.git"
pip install --no-deps trl peft accelerate bitsandbytes
```

Verify:
```bash
python -c "import unsloth; print('unsloth OK')"
```

---

## Step 2 — Convert care_plans.jsonl to HuggingFace dataset format

Create `llm/training_data/prepare_hf_dataset.py`:

```python
import json
from datasets import Dataset

rows = []
with open("llm/training_data/care_plans.jsonl", encoding="utf-8") as f:
    for line in f:
        ex = json.loads(line)
        # Alpaca-style: instruction + output
        rows.append({
            "instruction": ex["prompt"],
            "input": "",
            "output": ex["response"],
        })

ds = Dataset.from_list(rows)
ds.save_to_disk("llm/training_data/hf_dataset")
print(f"Saved {len(ds)} examples to hf_dataset/")
```

Run:
```bash
python llm/training_data/prepare_hf_dataset.py
```

---

## Step 3 — Load llama3.2:3b with unsloth FastLanguageModel

```python
from unsloth import FastLanguageModel

model, tokenizer = FastLanguageModel.from_pretrained(
    model_name="unsloth/Llama-3.2-3B-Instruct",
    max_seq_length=1024,
    dtype=None,           # auto-detect float16/bfloat16
    load_in_4bit=True,    # 4-bit quantisation for VRAM efficiency
)
```

---

## Step 4 — Apply LoRA adapters

```python
model = FastLanguageModel.get_peft_model(
    model,
    r=16,
    target_modules=["q_proj", "v_proj"],
    lora_alpha=16,
    lora_dropout=0,
    bias="none",
    use_gradient_checkpointing="unsloth",
    random_state=42,
)
```

---

## Step 5 — Training configuration

```python
from trl import SFTTrainer
from transformers import TrainingArguments
from datasets import load_from_disk

dataset = load_from_disk("llm/training_data/hf_dataset")

def format_example(example):
    return {"text": example["instruction"] + "\n\n" + example["output"]}

dataset = dataset.map(format_example)

trainer = SFTTrainer(
    model=model,
    tokenizer=tokenizer,
    train_dataset=dataset,
    dataset_text_field="text",
    max_seq_length=1024,
    args=TrainingArguments(
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        num_train_epochs=3,
        learning_rate=2e-4,
        warmup_steps=10,
        fp16=True,
        logging_steps=10,
        output_dir="llm/training_data/checkpoints",
        save_strategy="epoch",
        report_to="none",
    ),
)

trainer.train()
```

### Expected training time (NVIDIA GPU)

| GPU                          | VRAM  | Approx. time |
|------------------------------|-------|--------------|
| RTX 3060                     | 8 GB  | ~45 minutes  |
| RTX 3070 / 3080              | 8–10 GB | ~30 minutes |
| RTX 4060 / 4070              | 8–12 GB | ~20 minutes |

---

## Step 6 — Save as GGUF Q4_K_M quantisation

```python
model.save_pretrained_gguf(
    "llm/training_data/careguard-v1",
    tokenizer,
    quantization_method="q4_k_m",
)
```

This produces `llm/training_data/careguard-v1/model-Q4_K_M.gguf`.

---

## Step 7 — Register with Ollama using Modelfile.careguard

Edit `llm/Modelfile.careguard` — replace the `FROM` line with the
absolute path to the GGUF file:

```
FROM D:/CareGuard/llm/training_data/careguard-v1/model-Q4_K_M.gguf
```

Then register:
```bash
ollama create careguard-v1 -f llm/Modelfile.careguard
```

---

## Step 8 — Test the model

```bash
ollama run careguard-v1
```

Paste a sample prompt from `care_plans.jsonl` and verify the model
returns exactly 4 bullets referencing patient-specific data.

---

## Step 9 — Update ollama_client.py

In `llm/ollama_client.py`, change line 3:

```python
# Before
OLLAMA_MODEL = "llama3.2:3b"

# After
OLLAMA_MODEL = "careguard-v1"
```

Also align the `_build_prompt` function with the template used in
`care_plans.jsonl` so inference matches the fine-tuned distribution.

---

## Step 10 — Run health check

```bash
curl http://localhost:8000/health/full
```

Confirm the response shows `"llm_model": "careguard-v1"` and
`"llm_status": "ok"`.

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| CUDA out of memory | Reduce `per_device_train_batch_size` to 1 |
| unsloth install fails | Use `pip install unsloth` (stable release instead of git) |
| Ollama model not found | Run `ollama list` to verify registration |
| Bullets not formatted | Lower temperature to 0.2 in Modelfile.careguard |
