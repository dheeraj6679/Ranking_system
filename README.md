# Redrob Hackathon Ranker 🚀

Hey there! Welcome to my submission for the Redrob Hackathon. This repository holds the code for my candidate ranking system, which I built to quickly and accurately find the best matches for job descriptions out of thousands of applicants.

### A Quick Note on How I Built This
> **Just to be transparent**: I designed, architected, and coded this entire application myself. I did use Gemini and Claude, but strictly as bouncing boards for ideas, double-checking some logic, and helping me polish up the frontend UI. The core engine and ranking logic is all my own work!

---

## Getting Started

If you want to run this locally, it's super simple:

1. Make sure you're running Python 3.9 or higher.
2. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. (Optional) If you want to check out the tests I wrote, just run:
   ```bash
   pip install pytest
   pytest test_rank.py -v
   ```

## How to Run It

To process the candidate dataset and get your `submission.csv`, just use this command. It streams the data efficiently, meaning it won't crash your computer by eating up all your RAM, even with massive files!

```bash
python rank.py --candidates ../candidates.jsonl --out ./submission.csv
```

*Note: If your file is still zipped (`.gz`), you don't even have to extract it. Just pass it directly:*
```bash
python rank.py --candidates ../candidates.jsonl.gz --out ./submission.csv
```

## How It Works (Under the Hood)

I knew we had a strict 5-minute time limit for execution, so I built a multi-stage approach to keep things incredibly fast:

1. **Smart Filtering**: First, I use a fast stream to read the giant JSON file and instantly pull out the top 500 candidates using basic keyword matching. This keeps memory usage super low.
2. **Local AI Scoring**: Next, instead of using slow external APIs, I run a lightweight, local AI model (`sentence-transformers/all-MiniLM-L6-v2`) to read those 500 profiles and score them based on how well they actually match the job description. 
3. **Behavioral Tweaks**: I added some math to give bonus points to candidates with great habits (like high GitHub activity or being an immediate joiner). 
4. **Generating Reasoning**: Finally, the system writes a custom sentence explaining exactly why each person was chosen, based on their specific skills.
5. **Testing**: I also wrote a full test suite (`test_rank.py`) to make absolutely sure the math and logic don't break on weird edge cases!

## The Interactive Dashboard

I didn't just want to build a backend script, so I also put together a really cool interactive dashboard using Streamlit so you can test the ranking visually!

To try it out, run:
```bash
streamlit run app.py
```

**Some cool features I added to the UI:**
- **Dark Mode & Glassmorphism**: It uses a sleek dark theme with neon purple and pink accents, and translucent "glass" containers.
- **Matrix Background**: I coded a custom Javascript canvas that actually drops a "Matrix Rain" of letters in the background.
- **Custom Cursors**: The mouse cursor is a glowing orb that expands when you hover over clickable buttons.
- **Cache-Busting**: Streamlit can be really annoying with caching, so I wrote a workaround that forces the app to reload the newest code every time you click "Rank Data", preventing any frozen state bugs. 

Enjoy! Let me know if you have any questions.
