// Seven short 8-bit sounds, all made here from simple waves and rough noise. No sound files.
const Sounds = (() => {
  let context = null, on = true, lastFull = -10;
  const square = phase => phase % 1 < 0.5 ? 1 : -1;

  // Plays shape(time, length of one sample, noise) for the given seconds. Rounding to 1/8 gives the old console sound.
  function play(seconds, volume, shape) {
    if (!on || !context || context.state !== "running") return;
    const rate = context.sampleRate, buffer = context.createBuffer(1, Math.floor(rate * seconds), rate), data = buffer.getChannelData(0);
    let value = 0, next = 0;
    const noise = (t, pitch) => { if (t >= next) { value = Math.random() * 2 - 1; next = t + 1 / pitch; } return value; };
    for (let i = 0; i < data.length; i++) {
      const t = i / rate, end = Math.min(1, (seconds - t) / 0.01);
      data[i] = Math.round(shape(t, 1 / rate, noise) * end * 8) / 8;
    }
    const source = context.createBufferSource(), gain = context.createGain();
    source.buffer = buffer;
    gain.gain.value = volume;
    source.connect(gain).connect(context.destination);
    source.start();
  }

  return {
    // Browsers only allow sound after the visitor has clicked or pressed something.
    async wake() {
      if (!window.AudioContext) return;
      context = context || new AudioContext();
      if (context.state !== "running") await context.resume();
    },
    toggle() { on = !on; return on; },

    // A floor is removed: a thud, then bricks that fall lower and quieter.
    smash() {
      let phase = 0;
      play(0.42, 0.3, (t, dt, noise) => {
        const hit = t < 0.07 ? 0 : t < 0.16 ? 1 : 2, since = t - [0, 0.07, 0.16][hit];
        phase += (150 - 900 * Math.min(t, 0.1)) * dt;
        const thud = t < 0.1 ? square(phase) * (1 - t / 0.1) : 0;
        return 0.4 * thud + 0.6 * noise(t, [5200, 3400, 2100][hit]) * [1, 0.75, 0.55][hit] * Math.exp(-since * [28, 24, 16][hit]);
      });
    },
    // A floor is added: a block slides up, then lands.
    build() {
      let phase = 0;
      play(0.3, 0.2, (t, dt, noise) => {
        phase += (t < 0.16 ? 170 + 1900 * t : 95) * dt;
        if (t < 0.16) return 0.55 * square(phase);
        const fade = Math.exp(-(t - 0.16) * 30);
        return (0.6 * square(phase) + 0.35 * noise(t, 2600)) * fade;
      });
    },
    // A car breaks: a bang, then the motor winds down.
    broken() {
      let phase = 0;
      play(0.8, 0.22, (t, dt, noise) => {
        phase += (330 * Math.exp(-t * 3.2) + 14 * Math.sin(t * 70)) * dt;
        return 0.55 * square(phase) * (1 - t / 0.8) + 0.6 * noise(t, 3000) * Math.exp(-t * 26);
      });
    },
    // A car is repaired: the motor starts again.
    repaired() {
      let phase = 0;
      play(0.5, 0.18, (t, dt) => {
        phase += (70 + 260 * (1 - Math.exp(-t * 6)) + 10 * Math.sin(t * 60)) * dt;
        return 0.6 * square(phase) * Math.min(1, t / 0.05) * (1 - t / 0.5);
      });
    },
    // The car for the visitor's own call opens its doors. The two towers have different bells.
    ding(pitch) {
      play(0.6, 0.28, t => (0.7 * Math.sin(2 * Math.PI * pitch * t) + 0.3 * Math.sin(2 * Math.PI * pitch * 2.76 * t) * Math.exp(-t * 9)) * Math.exp(-t * 6));
    },
    // The first tower has got its whole crowd out, or up: four quick rising notes.
    finish() {
      const notes = [392, 494, 587, 784];
      let phase = 0;
      play(0.75, 0.2, (t, dt) => {
        const n = Math.min(3, Math.floor(t / 0.09)), since = t - n * 0.09;
        phase += notes[n] * dt;
        return 0.65 * square(phase) * Math.exp(-since * (n === 3 ? 5 : 9));
      });
    },
    // A car is full: two short low buzzes. At most one in five seconds, because busy towers fill cars all the time.
    full() {
      const now = performance.now() / 1000;
      if (now - lastFull < 5) return;
      lastFull = now;
      let phase = 0;
      play(0.24, 0.1, (t, dt) => {
        phase += 196 * dt;
        return t < 0.08 || t > 0.14 ? 0.7 * square(phase) : 0;
      });
    },
  };
})();
