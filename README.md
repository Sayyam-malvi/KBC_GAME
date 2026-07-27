# Kaun Banega Champion? — KBC-style Quiz Game

A Python (Flask) backend with an HTML/CSS/JS frontend styled like the KBC quiz stage:
gold spotlight beams, a glowing question podium, a live prize ladder, and three lifelines.

## Features
- 15-question ladder from Rs. 1,000 up to Rs. 1,00,00,000 (1 crore)
- Safe havens at question 5 and question 10 — a wrong answer drops you to the last one you passed
- Lifelines: **50:50**, **Audience Poll** (simulated, biased toward the right answer), **Flip the Question**
- Quit anytime to bank your current locked-in winnings
- Session-based game state (each browser session gets its own game)

## Setup

```bash
pip install flask
```

## Run

```bash
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## Project structure

```
kbc_game/
├── app.py              # Flask backend: questions, prize ladder, lifelines, game state
├── templates/
│   └── index.html      # Page structure
└── static/
    ├── style.css        # Stage styling (dark studio, gold/violet theme)
    └── script.js         # Frontend game logic, talks to the /api/* endpoints
```

## Customizing

- Add more questions per difficulty in the `QUESTION_BANK` dict in `app.py`.
- Change the prize ladder or currency by editing `PRIZE_LADDER` and `format_money()`.
- Adjust colors/fonts via the CSS custom properties at the top of `static/style.css`.
