BIG MODEL TEST

Trains a 589,824-weight story model on your graphics card at 4 bits per weight (the form it would
take inside the prime), so you can judge whether a model this size is good enough to be worth
a big search.

SETUP (once)
  1. Open "Anaconda Prompt" (or any terminal where "python" works).
  2. Install PyTorch with GPU support, and numpy:
       pip install torch --index-url https://download.pytorch.org/whl/cu126
       pip install numpy
     If PyTorch is already installed but can't see your GPU, run the first line with --force-reinstall.

RUN
  Double-click run_training.bat (or run "python train_600k.py" in that prompt).

  First it downloads about 200 MB of TinyStories (simple children's stories written by GPT-4,
  made for training tiny models) and prepares it, which takes a few minutes. Then it trains.
  My guess is 30 to 90 minutes on an RTX 3050; the window shows the real time left.

  Every 2,000 steps it writes a sample story. Press Ctrl+C to stop early; it still saves.
  The prime search can keep running at the same time: training mostly uses the graphics card.

OPTIONS
  python train_600k.py --quick              short test, a few minutes
  python train_600k.py --steps 40000        train longer
  python train_600k.py --data poems.txt     use your own text file instead of TinyStories

WHAT YOU GET (in the out folder)
  samples.txt       its writing as it trained. Read the last ones to judge it.
  model_4bit.json   the 4-bit weights: what would go in the prime
  tokenizer.json    its vocabulary
  checkpoint.pt     full training state

At the end it also prints a rough prime size and a rough search time for one PC like yours.
Those are estimates from the weights' compressibility and the search speed we measured.
