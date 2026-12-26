"""DinoPlay: GPT-1 fine-tuned to read an obstacle and name the move. `python dinoplay.py` trains it."""
import random, threading, time
from pathlib import Path
import torch
from transformers import AutoTokenizer, OpenAIGPTForSequenceClassification
import sim

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "model_ft"
BASE = "openai-community/openai-gpt"  # the public GPT-1 weights on Hugging Face

def prompt(kind, size, y, speed):
    return f"{kind.lower().replace('_', ' ')} count {size} height {y} speed {speed:.1f}"

def examples():
    rows = []
    for tenth in range(60, 140):
        v = tenth / 10
        for kind in ("CACTUS_SMALL", "CACTUS_LARGE"):
            for size in (1, 2, 3):
                if size == 1 or v >= (4 if kind == "CACTUS_SMALL" else 7):
                    rows.append((kind, size, 105 if kind == "CACTUS_SMALL" else 90, v))
        if v >= 7.7:  # birds appear from speed 8.5 and fly 0.8 faster or slower
            rows += [("PTERODACTYL", 1, y, v) for y in (100, 75, 50)]
    return [(r, sim.best_move(*r)) for r in rows]

def target(move):
    """Soft label: neighbouring jump distances are nearly as good as the best one."""
    t = torch.zeros(sim.NUM_CLASSES)
    c = sim.to_class(move)
    if c < 2:
        t[c] = 1
    else:
        for i in range(2, sim.NUM_CLASSES):
            t[i] = torch.exp(torch.tensor(-((i - c) ** 2) / 2.0))
    return t / t.sum()

def predict(model, tok, rows):
    batch = tok([prompt(*r) for r in rows], return_tensors="pt", padding=True)
    return model(**batch).logits.argmax(-1).tolist()

def evaluate(model, tok, data):
    model.eval()
    safe, err, jumps = 0, 0, 0
    with torch.inference_mode():
        classes = predict(model, tok, [r for r, _ in data])
    for (row, truth), c in zip(data, classes):
        mode, d = sim.from_class(c)
        safe += sim.survives(*row, mode, d if mode == "jump" else 420)
        if mode == truth[0] == "jump":
            err += abs(d - truth[1]); jumps += 1
    model.train()
    return safe / len(data), err / max(jumps, 1)

def train():
    torch.manual_seed(0); random.seed(0); torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(BASE)
    tok.pad_token = tok.unk_token
    model = OpenAIGPTForSequenceClassification.from_pretrained(BASE, num_labels=sim.NUM_CLASSES)
    model.config.pad_token_id = tok.pad_token_id
    for p in model.transformer.parameters():
        p.requires_grad = False
    for block in model.transformer.h[8:]:  # tune the top 4 of 12 layers; all 12 still run
        for p in block.parameters():
            p.requires_grad = True
    print("trainable parameters:", sum(p.numel() for p in model.parameters() if p.requires_grad), flush=True)

    t0 = time.time()
    data = examples()
    test = [e for e in data if round(e[0][3] * 10) % 10 == 5]  # speeds never seen in training
    fit = [e for e in data if round(e[0][3] * 10) % 10 != 5]
    print(f"{len(fit)} training and {len(test)} held-out examples ({time.time() - t0:.0f} s)", flush=True)
    opt = torch.optim.AdamW([
        {"params": [p for p in model.transformer.parameters() if p.requires_grad], "lr": 1e-4},
        {"params": model.score.parameters(), "lr": 2e-3},
    ])
    best = (-1, 0)
    model.train()
    for epoch in range(1, 81):
        random.shuffle(fit)
        total = 0
        for i in range(0, len(fit), 32):
            chunk = fit[i:i + 32]
            batch = tok([prompt(*r) for r, _ in chunk], return_tensors="pt", padding=True)
            logp = model(**batch).logits.log_softmax(-1)
            loss = -(torch.stack([target(m) for _, m in chunk]) * logp).sum(-1).mean()
            loss.backward(); opt.step(); opt.zero_grad(set_to_none=True)
            total += loss.item() * len(chunk)
        if epoch == 1 or epoch % 4 == 0:
            safe, err = evaluate(model, tok, test)
            print(f"epoch {epoch}: loss {total / len(fit):.3f}, unseen speeds: {safe:.1%} safe, "
                  f"jump error {err:.1f} px ({(time.time() - t0) / 60:.1f} min)", flush=True)
            if (safe, -err) > best:
                best = (safe, -err)
                model.save_pretrained(OUT); tok.save_pretrained(OUT)
            if safe == 1.0 and err < 6:
                break
    print(f"done: best {best[0]:.1%} safe, saved to {OUT}", flush=True)

def load_player():
    if not (OUT / "model.safetensors").exists():
        raise SystemExit("No weights in model_ft/. Run `python get_weights.py` or `python dinoplay.py` first.")
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(OUT)
    model = OpenAIGPTForSequenceClassification.from_pretrained(OUT).eval()
    # Full precision on purpose: int8 quantization broke the moves (34/76 safe instead of 76/76).
    lock = threading.Lock()

    def decide(kind, size, y, speed):
        with lock, torch.inference_mode():
            ids = tok(prompt(kind, size, y, speed), return_tensors="pt")
            return sim.from_class(model(**ids).logits[0].argmax().item())

    decide("CACTUS_SMALL", 1, 105, 6.0)  # warm up
    return decide

if __name__ == "__main__":
    train()
