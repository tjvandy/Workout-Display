/**
 * Audible cues for the workout display:
 *  - Timer: a warning beep at 30 seconds remaining, a beep each second for
 *    the last 10, and a distinct cheerful chime whenever a countdown/EMOM
 *    phase finishes.
 *  - Heart rate: a distinct double-beep warning as soon as BPM enters the
 *    highest ("red") zone, repeating every 5 seconds while it stays there.
 * Tones are generated with the Web Audio API (no audio files needed).
 *
 * EMOM's phase/round only ever change *after* crossing zero (the backend
 * advances to the next phase eagerly), so a "seconds === 0" reading is
 * never actually observable there — the finish chime for EMOM is instead
 * detected by watching for the phase/round identity itself changing.
 */

let audioCtx = null;

function getAudioCtx() {
  if (!audioCtx) {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  }
  if (audioCtx.state === "suspended") {
    audioCtx.resume().catch(() => {});
  }
  return audioCtx;
}

function playTone(freq, startOffset, duration, gainValue) {
  const ctx = getAudioCtx();
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = "sine";
  osc.frequency.value = freq;
  gain.gain.value = gainValue;
  osc.connect(gain);
  gain.connect(ctx.destination);
  const startTime = ctx.currentTime + startOffset;
  osc.start(startTime);
  osc.stop(startTime + duration);
}

function playBeep() {
  playTone(880, 0, 0.15, 0.3);
}

function playDoneChime() {
  playTone(659.25, 0, 0.12, 0.3); // E5
  playTone(783.99, 0.13, 0.12, 0.3); // G5
  playTone(1046.5, 0.26, 0.22, 0.3); // C6
}

function playHrWarning() {
  // Two quick low beeps — deliberately distinct from the single 880Hz
  // countdown beep and the ascending finish chime, so the two alert types
  // are distinguishable by ear.
  playTone(740, 0, 0.12, 0.35);
  playTone(740, 0.18, 0.12, 0.35);
}

let prevPhaseKey = null;
let lastTickKey = null;

function maybeBeep(t) {
  if (!t.beep_enabled || t.mode === "stopwatch") {
    prevPhaseKey = null;
    lastTickKey = null;
    return;
  }

  if (t.mode === "emom") {
    const phaseKey = `${t.phase}:${t.current_round}`;
    if (prevPhaseKey !== null && phaseKey !== prevPhaseKey && (t.phase === "done" || t.running)) {
      playDoneChime();
    }
    prevPhaseKey = phaseKey;
  } else {
    prevPhaseKey = null;
  }

  const countingDown = t.mode === "countdown" || (t.mode === "emom" && t.phase !== "done");
  if (!countingDown || !t.running) {
    lastTickKey = null;
    return;
  }

  const secs = Math.round(t.seconds);
  const tickKey = `${t.mode}:${t.phase || ""}:${secs}`;
  if (tickKey === lastTickKey) return;
  lastTickKey = tickKey;

  if (t.mode === "countdown" && secs === 0) {
    playDoneChime();
  } else if (secs === 30 || (secs >= 1 && secs <= 10)) {
    playBeep();
  }
}

let hrWarningTicksSinceLastBeep = null; // null = not currently in the red zone

function maybeBeepHr(zone) {
  if (zone !== "red") {
    hrWarningTicksSinceLastBeep = null;
    return;
  }
  if (hrWarningTicksSinceLastBeep === null) {
    playHrWarning();
    hrWarningTicksSinceLastBeep = 0;
    return;
  }
  hrWarningTicksSinceLastBeep += 1;
  if (hrWarningTicksSinceLastBeep >= 5) {
    playHrWarning();
    hrWarningTicksSinceLastBeep = 0;
  }
}
