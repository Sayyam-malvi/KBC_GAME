const startScreen = document.getElementById('start-screen');
const gameScreen = document.getElementById('game-screen');
const endScreen = document.getElementById('end-screen');

const questionIndexEl = document.getElementById('question-index');
const questionTextEl = document.getElementById('question-text');
const optionsGrid = document.getElementById('options-grid');
const nextPrizeAmountEl = document.getElementById('next-prize-amount');
const ladderEl = document.getElementById('ladder');
const pollPanel = document.getElementById('poll-panel');
const pollBars = document.getElementById('poll-bars');

const lifelineFifty = document.getElementById('lifeline-fifty');
const lifelineAudience = document.getElementById('lifeline-audience');
const lifelineFlip = document.getElementById('lifeline-flip');

const btnStart = document.getElementById('btn-start');
const btnAgain = document.getElementById('btn-again');
const btnQuit = document.getElementById('btn-quit');

const endEyebrow = document.getElementById('end-eyebrow');
const endAmount = document.getElementById('end-amount');
const endMessage = document.getElementById('end-message');

let currentState = null;
let answering = false;

function showScreen(el) {
  [startScreen, gameScreen, endScreen].forEach(s => s.classList.add('hidden'));
  el.classList.remove('hidden');
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    method: opts.method || 'GET',
    headers: { 'Content-Type': 'application/json' },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  return res.json();
}

function renderLadder(state) {
  ladderEl.innerHTML = '';
  const total = state.total_questions;
  for (let i = 0; i < total; i++) {
    const li = document.createElement('li');
    const isSafe = state.safe_havens.includes(i);
    const isCurrent = i === state.level && !state.game_over;
    const isPassed = i < state.level;
    if (isSafe) li.classList.add('safe');
    if (isCurrent) li.classList.add('current');
    if (isPassed) li.classList.add('passed');
    li.innerHTML = `<span class="lv">${i + 1}</span><span>${state.prize_ladder[i]}</span>`;
    ladderEl.appendChild(li);
  }
}

function renderQuestion(state) {
  answering = false;
  pollPanel.classList.add('hidden');
  pollBars.innerHTML = '';

  if (!state.current_question) return;
  questionIndexEl.textContent = `Question ${state.level + 1} of ${state.total_questions}`;
  questionTextEl.textContent = state.current_question.text;
  nextPrizeAmountEl.textContent = state.next_prize;

  optionsGrid.innerHTML = '';
  const letters = ['A', 'B', 'C', 'D'];
  state.current_question.options.forEach((opt, idx) => {
    const btn = document.createElement('button');
    btn.className = 'option-btn';
    if (opt === null) {
      btn.classList.add('removed');
      btn.disabled = true;
    } else {
      btn.innerHTML = `<span class="opt-letter">${letters[idx]}</span><span>${opt}</span>`;
      btn.addEventListener('click', () => handleAnswer(idx, btn));
    }
    optionsGrid.appendChild(btn);
  });

  // Lifeline button states
  lifelineFifty.disabled = !state.lifelines.fifty_fifty;
  lifelineFifty.classList.toggle('used', !state.lifelines.fifty_fifty);
  lifelineAudience.disabled = !state.lifelines.audience_poll;
  lifelineAudience.classList.toggle('used', !state.lifelines.audience_poll);
  lifelineFlip.disabled = !state.lifelines.flip_question;
  lifelineFlip.classList.toggle('used', !state.lifelines.flip_question);
}

async function handleAnswer(idx, btnEl) {
  if (answering) return;
  answering = true;
  btnEl.classList.add('locked-in');

  await new Promise(r => setTimeout(r, 900)); // dramatic pause, KBC-style

  const data = await api('/api/answer', { method: 'POST', body: { option: idx } });
  const { result, state } = data;
  currentState = state;

  const allBtns = Array.from(optionsGrid.querySelectorAll('.option-btn'));
  allBtns.forEach((b, i) => {
    if (i === result.correct_option) b.classList.add('correct');
    if (i === idx && !result.correct) b.classList.add('incorrect');
    b.disabled = true;
    b.classList.remove('locked-in');
  });

  await new Promise(r => setTimeout(r, 1400));

  if (state.game_over) {
    endGame(state, result.correct ? 'won_all' : 'wrong');
  } else {
    renderQuestion(state);
    renderLadder(state);
  }
}

function endGame(state, forcedStatus) {
  const status = forcedStatus || state.status;
  showScreen(endScreen);
  endAmount.textContent = state.won_amount;
  if (status === 'won_all') {
    endEyebrow.textContent = 'Crorepati!';
    endMessage.textContent = 'You answered all 15 questions correctly. A flawless run on the big stage.';
  } else if (status === 'quit') {
    endEyebrow.textContent = 'Walked Away';
    endMessage.textContent = 'You quit while you were ahead and locked in your winnings.';
  } else {
    endEyebrow.textContent = 'Game Over';
    endMessage.textContent = 'That answer wasn\'t correct — but you keep your safe haven winnings.';
  }
}

async function startNewGame() {
  const state = await api('/api/new_game', { method: 'POST' });
  currentState = state;
  showScreen(gameScreen);
  renderQuestion(state);
  renderLadder(state);
}

btnStart.addEventListener('click', startNewGame);
btnAgain.addEventListener('click', startNewGame);

btnQuit.addEventListener('click', async () => {
  if (!currentState || currentState.game_over) return;
  const state = await api('/api/quit', { method: 'POST' });
  currentState = state;
  endGame(state, 'quit');
});

lifelineFifty.addEventListener('click', async () => {
  if (lifelineFifty.disabled) return;
  const state = await api('/api/lifeline/fifty_fifty', { method: 'POST' });
  currentState = state;
  renderQuestion(state);
});

lifelineAudience.addEventListener('click', async () => {
  if (lifelineAudience.disabled) return;
  const data = await api('/api/lifeline/audience_poll', { method: 'POST' });
  currentState = data.state;
  renderQuestion(data.state);
  pollPanel.classList.remove('hidden');
  pollBars.innerHTML = '';
  const letters = ['A', 'B', 'C', 'D'];
  Object.entries(data.poll).forEach(([idx, pct]) => {
    const row = document.createElement('div');
    row.className = 'poll-bar-row';
    row.innerHTML = `
      <span>${letters[idx]}</span>
      <div class="poll-bar-track"><div class="poll-bar-fill" style="width:${pct}%"></div></div>
      <span>${pct}%</span>
    `;
    pollBars.appendChild(row);
  });
});

lifelineFlip.addEventListener('click', async () => {
  if (lifelineFlip.disabled) return;
  const state = await api('/api/lifeline/flip_question', { method: 'POST' });
  currentState = state;
  renderQuestion(state);
});

// Initial screen
showScreen(startScreen);
