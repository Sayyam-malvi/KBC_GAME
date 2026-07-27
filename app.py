import random
from flask import Flask, render_template, request, jsonify, session

app = Flask(__name__)
app.secret_key = "kbc-dev-secret-change-me"

# ---------------------------------------------------------------------------
# Prize ladder (Indian Rupees, classic 15-question KBC ladder)
# ---------------------------------------------------------------------------
PRIZE_LADDER = [
    1_000, 2_000, 3_000, 5_000, 10_000,          # Q1-5
    20_000, 40_000, 80_000, 1_60_000, 3_20_000,  # Q6-10
    6_40_000, 12_50_000, 25_00_000, 50_00_000,   # Q11-14
    1_00_00_000,                                 # Q15 (crorepati!)
]
SAFE_HAVENS = {4, 9}  # 0-indexed positions of Q5 and Q10 (guaranteed amounts)

# ---------------------------------------------------------------------------
# Question bank — grouped roughly by difficulty (easy -> hard)
# Each question: text, 4 options, index of correct option
# ---------------------------------------------------------------------------
QUESTION_BANK = {
    "easy": [
        {"q": "Which planet is known as the Red Planet?",
         "options": ["Venus", "Mars", "Jupiter", "Saturn"], "answer": 1},
        {"q": "How many days are there in a leap year?",
         "options": ["364", "365", "366", "367"], "answer": 2},
        {"q": "What is the capital city of Japan?",
         "options": ["Seoul", "Beijing", "Tokyo", "Bangkok"], "answer": 2},
        {"q": "Which ocean is the largest by surface area?",
         "options": ["Atlantic", "Indian", "Arctic", "Pacific"], "answer": 3},
        {"q": "What is the chemical symbol for water?",
         "options": ["H2O", "CO2", "O2", "NaCl"], "answer": 0},
        {"q": "Who wrote the play 'Romeo and Juliet'?",
         "options": ["Charles Dickens", "William Shakespeare", "Mark Twain", "Leo Tolstoy"], "answer": 1},
        {"q": "Which is the largest mammal in the world?",
         "options": ["African Elephant", "Blue Whale", "Giraffe", "Polar Bear"], "answer": 1},
        {"q": "How many continents are there on Earth?",
         "options": ["5", "6", "7", "8"], "answer": 2},
    ],
    "medium": [
        {"q": "The 'Nine-Dot Problem' is used in psychology to illustrate what concept?",
         "options": ["Confirmation bias", "Thinking outside the box", "Groupthink", "Cognitive dissonance"], "answer": 1},
        {"q": "Which Indian classical dance form originated in Tamil Nadu?",
         "options": ["Kathak", "Odissi", "Bharatanatyam", "Manipuri"], "answer": 2},
        {"q": "The currency 'Won' is used in which countries?",
         "options": ["North and South Korea", "China and Taiwan", "Vietnam and Laos", "Thailand and Myanmar"], "answer": 0},
        {"q": "Which gas makes up the majority of Earth's atmosphere?",
         "options": ["Oxygen", "Carbon Dioxide", "Nitrogen", "Hydrogen"], "answer": 2},
        {"q": "The Great Barrier Reef is located off the coast of which country?",
         "options": ["Brazil", "Australia", "South Africa", "Indonesia"], "answer": 1},
        {"q": "Who painted the ceiling of the Sistine Chapel?",
         "options": ["Leonardo da Vinci", "Raphael", "Michelangelo", "Donatello"], "answer": 2},
        {"q": "Which river is the longest in the world?",
         "options": ["Amazon", "Nile", "Yangtze", "Mississippi"], "answer": 1},
        {"q": "In cricket, what is the term for a batsman scoring 100 runs in a single innings called?",
         "options": ["A duck", "A century", "A hat-trick", "A maiden"], "answer": 1},
        {"q": "Which element has the atomic number 1?",
         "options": ["Helium", "Oxygen", "Hydrogen", "Carbon"], "answer": 2},
        {"q": "The Eiffel Tower is built primarily from which material?",
         "options": ["Steel", "Wrought iron", "Concrete", "Aluminium"], "answer": 1},
    ],
    "hard": [
        {"q": "Which mathematician is credited with developing the theory of general relativity?",
         "options": ["Isaac Newton", "Niels Bohr", "Albert Einstein", "Max Planck"], "answer": 2},
        {"q": "The Treaty of Westphalia, signed in 1648, primarily ended which conflict?",
         "options": ["The Hundred Years' War", "The Thirty Years' War", "The Napoleonic Wars", "The War of Spanish Succession"], "answer": 1},
        {"q": "Which Nobel laureate wrote the novel 'One Hundred Years of Solitude'?",
         "options": ["Pablo Neruda", "Mario Vargas Llosa", "Gabriel Garcia Marquez", "Jorge Luis Borges"], "answer": 2},
        {"q": "In quantum mechanics, the Heisenberg Uncertainty Principle relates which pair of properties?",
         "options": ["Mass and energy", "Position and momentum", "Charge and spin", "Time and temperature"], "answer": 1},
        {"q": "Which Mughal emperor built the Red Fort in Delhi?",
         "options": ["Akbar", "Humayun", "Shah Jahan", "Aurangzeb"], "answer": 2},
        {"q": "The 'Higgs boson' particle is associated with which fundamental phenomenon?",
         "options": ["Nuclear fission", "Giving particles mass", "Electromagnetic induction", "Radioactive decay"], "answer": 1},
        {"q": "Which ancient wonder of the world was located in Alexandria, Egypt?",
         "options": ["Colossus of Rhodes", "Hanging Gardens", "The Lighthouse (Pharos)", "Statue of Zeus"], "answer": 2},
    ],
}

DIFFICULTY_BY_LEVEL = (
    ["easy"] * 5 + ["medium"] * 5 + ["hard"] * 5
)


def build_game_questions():
    """Pick 15 non-repeating questions matched to the classic difficulty curve."""
    pools = {k: v[:] for k, v in QUESTION_BANK.items()}
    for pool in pools.values():
        random.shuffle(pool)
    used_idx = {"easy": 0, "medium": 0, "hard": 0}
    game_qs = []
    for diff in DIFFICULTY_BY_LEVEL:
        pool = pools[diff]
        idx = used_idx[diff] % len(pool)
        game_qs.append(pool[idx])
        used_idx[diff] += 1
    return game_qs


def new_game_state():
    questions = build_game_questions()
    return {
        "questions": questions,
        "level": 0,  # 0-indexed, current question
        "locked_amount": 0,
        "lifelines": {"fifty_fifty": True, "audience_poll": True, "flip_question": True},
        "removed_options": {},  # level -> list of removed option indices
        "game_over": False,
        "won_amount": 0,
        "status": "playing",  # playing | won_all | quit | wrong
    }


def format_money(amount):
    # Indian numbering format e.g. 1,00,00,000
    s = str(amount)
    if len(s) <= 3:
        return "Rs. " + s
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while len(rest) > 2:
        parts.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.insert(0, rest)
    return "Rs. " + ",".join(parts) + "," + last3


def public_state(state):
    """Return only what the frontend should see (no correct-answer leakage)."""
    level = state["level"]
    total_q = len(state["questions"])
    current_q = None
    if not state["game_over"] and level < total_q:
        q = state["questions"][level]
        removed = state["removed_options"].get(level, [])
        options = [None if i in removed else opt for i, opt in enumerate(q["options"])]
        current_q = {"text": q["q"], "options": options}
    return {
        "level": level,
        "total_questions": total_q,
        "current_question": current_q,
        "prize_ladder": [format_money(p) for p in PRIZE_LADDER],
        "safe_havens": sorted(SAFE_HAVENS),
        "locked_amount": format_money(state["locked_amount"]),
        "next_prize": format_money(PRIZE_LADDER[level]) if level < total_q else None,
        "lifelines": state["lifelines"],
        "game_over": state["game_over"],
        "won_amount": format_money(state["won_amount"]) if state["game_over"] else None,
        "status": state["status"],
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/new_game", methods=["POST"])
def api_new_game():
    session["game"] = new_game_state()
    return jsonify(public_state(session["game"]))


@app.route("/api/state", methods=["GET"])
def api_state():
    if "game" not in session:
        session["game"] = new_game_state()
    return jsonify(public_state(session["game"]))


@app.route("/api/answer", methods=["POST"])
def api_answer():
    state = session.get("game")
    if not state or state["game_over"]:
        return jsonify({"error": "No active game"}), 400

    data = request.get_json(force=True)
    chosen = data.get("option")
    level = state["level"]
    question = state["questions"][level]
    correct_idx = question["answer"]
    is_correct = (chosen == correct_idx)

    result = {
        "correct": is_correct,
        "correct_option": correct_idx,
        "amount_won": None,
    }

    if is_correct:
        state["locked_amount"] = PRIZE_LADDER[level]
        if level == len(state["questions"]) - 1:
            state["game_over"] = True
            state["won_amount"] = PRIZE_LADDER[level]
            state["status"] = "won_all"
        else:
            state["level"] += 1
    else:
        # Wrong answer: fall back to last safe haven crossed
        safe_amount = 0
        for i in sorted(SAFE_HAVENS):
            if level > i:
                safe_amount = PRIZE_LADDER[i]
        state["won_amount"] = safe_amount
        state["game_over"] = True
        state["status"] = "wrong"

    result["amount_won"] = format_money(state["won_amount"]) if state["game_over"] else None
    session["game"] = state
    return jsonify({"result": result, "state": public_state(state)})


@app.route("/api/quit", methods=["POST"])
def api_quit():
    state = session.get("game")
    if not state or state["game_over"]:
        return jsonify({"error": "No active game"}), 400
    state["won_amount"] = state["locked_amount"]
    state["game_over"] = True
    state["status"] = "quit"
    session["game"] = state
    return jsonify(public_state(state))


@app.route("/api/lifeline/fifty_fifty", methods=["POST"])
def lifeline_fifty_fifty():
    state = session.get("game")
    if not state or state["game_over"]:
        return jsonify({"error": "No active game"}), 400
    if not state["lifelines"]["fifty_fifty"]:
        return jsonify({"error": "Lifeline already used"}), 400

    level = state["level"]
    question = state["questions"][level]
    correct = question["answer"]
    wrong_options = [i for i in range(4) if i != correct]
    random.shuffle(wrong_options)
    removed = wrong_options[:2]
    state["removed_options"][level] = removed
    state["lifelines"]["fifty_fifty"] = False
    session["game"] = state
    return jsonify(public_state(state))


@app.route("/api/lifeline/audience_poll", methods=["POST"])
def lifeline_audience_poll():
    state = session.get("game")
    if not state or state["game_over"]:
        return jsonify({"error": "No active game"}), 400
    if not state["lifelines"]["audience_poll"]:
        return jsonify({"error": "Lifeline already used"}), 400

    level = state["level"]
    question = state["questions"][level]
    correct = question["answer"]
    removed = state["removed_options"].get(level, [])
    live_options = [i for i in range(4) if i not in removed]

    # Simulate audience votes, biased toward the correct answer
    weights = {i: random.uniform(5, 20) for i in live_options}
    weights[correct] = weights.get(correct, 0) + random.uniform(35, 55)
    total = sum(weights.values())
    percentages = {str(i): round((w / total) * 100) for i, w in weights.items()}

    # Fix rounding so it sums to 100
    diff = 100 - sum(percentages.values())
    keys = list(percentages.keys())
    if keys:
        percentages[keys[0]] = percentages[keys[0]] + diff

    state["lifelines"]["audience_poll"] = False
    session["game"] = state
    return jsonify({"poll": percentages, "state": public_state(state)})


@app.route("/api/lifeline/flip_question", methods=["POST"])
def lifeline_flip_question():
    state = session.get("game")
    if not state or state["game_over"]:
        return jsonify({"error": "No active game"}), 400
    if not state["lifelines"]["flip_question"]:
        return jsonify({"error": "Lifeline already used"}), 400

    level = state["level"]
    diff = DIFFICULTY_BY_LEVEL[level]
    pool = [q for q in QUESTION_BANK[diff] if q not in state["questions"]]
    if pool:
        new_q = random.choice(pool)
        state["questions"][level] = new_q
        state["removed_options"].pop(level, None)

    state["lifelines"]["flip_question"] = False
    session["game"] = state
    return jsonify(public_state(state))


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
