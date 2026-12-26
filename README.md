# DinoPlay

GPT-1 (2018), fine-tuned to play the Chrome Dino game at normal speed. The game is included.

## Play it yourself

Open `game/index.html` in a browser. Space or Up jumps, Down ducks.

## Watch DinoPlay play it

```
python -m venv venv
venv\Scripts\activate          # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python get_weights.py          # about 470 MB
python play.py dinoplay
```

Open <http://127.0.0.1:8765/?runs=3> and keep the tab visible, as browsers pause hidden games.
`python play.py rule` runs the rule bot instead, which needs no weights.

## How it works

- `agent.js` runs in the page. When an obstacle appears, it sends its type, size, height and speed to `play.py`, then presses the arrow keys. The model reads that as text; it does not see the screen.
- The model sees a line such as `cactus small count 2 height 105 speed 6.6` and picks one class: run, duck, or jump at one of 80 distances.
- `sim.py` replays the game's own jump and collision rules to find the right move, which provides the training examples.
- `dinoplay.py` fine-tunes the top 4 of GPT-1's 12 layers plus a new output layer.

## Results

Measured on a laptop CPU (Ryzen 5 3500U, no usable GPU):

- Training: about 7 minutes.
- Speeds held out of training: gets past 100% of obstacles, jump distance off by 2.1 px on average.
- One answer: about 90 ms.
- In the real game: finished runs of 8,718 and 5,090 points at top speed.

Int8 quantization made it faster but broke its moves (34 of 76 low-speed cases safe instead of 76), so it runs at full precision.

## Limits

The game has only a few hundred distinct situations, so a lookup table could play it just as well. This is a fun experiment in what an old, small language model can learn, not a good way to build a game bot.

## Train it again

```
python dinoplay.py
```

This downloads GPT-1 from Hugging Face the first time.

## License

The DinoPlay code and weights are MIT (see `LICENSE`). The game in `game/` keeps its own BSD 3-Clause license.

## Credits

- Game: [wayou/t-rex-runner](https://github.com/wayou/t-rex-runner), extracted from Chromium, BSD 3-Clause (see `game/LICENSE`), commit 5455bfa. The game code is unmodified; its README and demo GIFs are left out.
- Model: [GPT-1](https://huggingface.co/openai-community/openai-gpt) by OpenAI, MIT.
- Built with the help of Claude.
