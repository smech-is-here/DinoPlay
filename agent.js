// Plays the real game: asks the local server once per obstacle, then presses the arrow keys.
(function () {
    const key = (type, code) => document.dispatchEvent(new KeyboardEvent(type, { keyCode: code, which: code, bubbles: true }));
    const results = [];
    let ducking = false, wasCrashed = false, started = false, late = 0, beat = 0;
    const panel = document.createElement('pre');
    document.body.appendChild(panel);

    function ask(o, speed) {
        o.decision = 'waiting';
        fetch('/decide', { method: 'POST', body: JSON.stringify({ kind: o.typeConfig.type, size: o.size, y: o.yPos, speed: speed }) })
            .then(r => r.json()).then(d => { o.decision = d; });
    }

    function frame() {
        requestAnimationFrame(frame);
        const g = window.Runner && Runner.instance_;
        if (!g || !g.tRex) return;
        if (!started) { started = true; key('keydown', 38); setTimeout(() => key('keyup', 38), 200); return; }
        if (g.crashed) {
            if (!wasCrashed) {
                wasCrashed = true;
                const run = { score: Math.round(Math.ceil(g.distanceRan) * 0.025), speed: +g.currentSpeed.toFixed(2), lateAnswers: late };
                results.push(run); late = 0;
                fetch('/score', { method: 'POST', body: JSON.stringify(run) });
                if (results.length < (+new URLSearchParams(location.search).get('runs') || 3)) setTimeout(() => { wasCrashed = false; ducking = false; g.restart(); }, 1500);
            }
            panel.textContent = results.map((r, i) => `run ${i + 1}: ${r.score} (speed ${r.speed})`).join('\n');
            return;
        }
        if (performance.now() - beat > 5000) {
            beat = performance.now();
            fetch('/score', { method: 'POST', body: JSON.stringify({ alive: true, score: Math.round(Math.ceil(g.distanceRan) * 0.025), speed: +g.currentSpeed.toFixed(2), lateAnswers: late }) });
        }
        const t = g.tRex, obstacles = g.horizon.obstacles;
        for (const o of obstacles) if (!o.decision) ask(o, +(g.currentSpeed + (o.speedOffset || 0)).toFixed(2));
        const next = obstacles.find(o => o.xPos + o.width > t.xPos);
        const d = next && next.decision;
        if (ducking && !(d && d.move === 'duck' && next.xPos - t.xPos < 120)) { key('keyup', 40); ducking = false; }
        if (!next) return;
        const ahead = next.xPos - t.xPos;
        if (d === 'waiting') { if (ahead < 150 && !next.late) { next.late = true; late++; } return; }
        if (d.move === 'jump' && ahead <= d.distance && !t.jumping) { key('keydown', 38); }
        else if (d.move === 'duck' && ahead < 120 && !t.jumping && !ducking) { key('keydown', 40); ducking = true; }
    }
    requestAnimationFrame(frame);
})();
