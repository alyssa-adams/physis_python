"""Web-based visualization server for Physis.

Run with: python -m physis.web_server
Then open http://localhost:8080 in your browser.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import HTTPServer, SimpleHTTPRequestHandler
from typing import Any

from .core import Physis
from .config import Configuration
from .lifespace import Lattice2DLifeSpace


class PhysisState:
    """Global simulation state."""

    sim: Physis | None = None
    config: Configuration | None = None
    running: bool = False
    paused: bool = False
    updates: int = 0
    width: int = 80
    height: int = 60
    initial_organisms: int = 5
    updates_per_tick: int = 5
    lock = threading.Lock()


def init_simulation() -> None:
    """Initialize or reset the simulation."""
    config = Configuration(
        lattice_x_size=PhysisState.width,
        lattice_y_size=PhysisState.height,
    )
    PhysisState.config = config
    PhysisState.sim = Physis(config)
    PhysisState.updates = 0

    # Inject initial organisms
    for _ in range(PhysisState.initial_organisms):
        try:
            PhysisState.sim.inject_organism("physis/data/genebank/mar.short")
        except Exception as e:
            print(f"Warning: Could not inject organism: {e}")


def get_grid_state() -> dict[str, Any]:
    """Get current grid state - optimized to only send living organisms."""
    with PhysisState.lock:
        if PhysisState.sim is None:
            return {"error": "No simulation"}

        sim = PhysisState.sim
        lifespace = sim.lifespace

        if not isinstance(lifespace, Lattice2DLifeSpace):
            return {"error": "Unsupported lifespace"}

        width, height = lifespace.dimensions

        # Only send living organisms (much more efficient)
        organisms = []
        for y in range(height):
            for x in range(width):
                org = lifespace.get_organism_at(x, y)
                if org and org.is_alive:
                    genome = org.get_genome()
                    size = len(genome.instructions) if genome else 10
                    organisms.append(
                        {
                            "x": x,
                            "y": y,
                            "age": org.age,
                            "merit": org.merit,
                            "size": size,
                        }
                    )

        return {
            "width": width,
            "height": height,
            "organisms": organisms,
            "updates": PhysisState.updates,
            "living": len(organisms),
            "paused": PhysisState.paused,
        }


def simulation_loop() -> None:
    """Background simulation loop."""
    while PhysisState.running:
        if not PhysisState.paused and PhysisState.sim:
            # Run updates in small batches to avoid holding lock too long
            updates_remaining = PhysisState.updates_per_tick
            while updates_remaining > 0 and not PhysisState.paused:
                batch_size = min(5, updates_remaining)  # Max 5 updates per lock
                with PhysisState.lock:
                    for _ in range(batch_size):
                        if PhysisState.sim and not PhysisState.paused:
                            PhysisState.sim.update()
                            PhysisState.updates += 1
                updates_remaining -= batch_size
        time.sleep(0.016)  # ~60 FPS tick rate


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Physis - Digital Evolution</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
               background: #1a1a2e; color: #eee; min-height: 100vh;
               display: flex; flex-direction: column; align-items: center; padding: 20px; }
        h1 { color: #64b5f6; margin-bottom: 10px; font-weight: 300; font-size: 2em; }
        .container { display: flex; gap: 20px; flex-wrap: wrap; justify-content: center; }
        #canvas { border: 2px solid #333; border-radius: 8px; background: #16213e; }
        .sidebar { background: #16213e; padding: 20px; border-radius: 8px; min-width: 200px; }
        .stat { margin: 10px 0; display: flex; justify-content: space-between; }
        .stat-label { color: #888; } .stat-value { color: #64b5f6; font-weight: bold; }
        .controls { margin-top: 20px; display: flex; flex-direction: column; gap: 10px; }
        button { background: #0f3460; color: #fff; border: none; padding: 12px 20px;
                 border-radius: 6px; cursor: pointer; font-size: 14px; transition: background 0.2s; }
        button:hover { background: #1a4f7a; } button.active { background: #e94560; }
        button.danger { background: #7c2335; } button.danger:hover { background: #a02d47; }
        .slider-group { margin: 15px 0; }
        .slider-group label { display: block; color: #888; margin-bottom: 5px; font-size: 13px; }
        .slider-group input[type="range"] { width: 100%; cursor: pointer; }
        .slider-value { color: #64b5f6; font-weight: bold; float: right; }
        .checkbox-group { margin: 15px 0; display: flex; align-items: center; gap: 10px; }
        .checkbox-group input[type="checkbox"] { width: 18px; height: 18px; cursor: pointer; }
        .checkbox-group label { color: #888; font-size: 13px; cursor: pointer; }
        .legend { margin-top: 20px; padding-top: 20px; border-top: 1px solid #333; }
        .legend-item { display: flex; align-items: center; gap: 10px; margin: 8px 0; font-size: 13px; }
        .legend-color { width: 20px; height: 20px; border-radius: 3px; }
        .status { font-size: 12px; color: #666; margin-top: 20px; }
    </style>
</head>
<body>
    <h1>Physis</h1>
    <p style="color: #666; margin-bottom: 20px;">Python implementation of the <a href="https://physis.sourceforge.net/" style="color: #64b5f6;">original Physis</a> digital evolution simulator (Java)</p>
    <div class="container">
        <canvas id="canvas" width="800" height="600"></canvas>
        <div class="sidebar">
            <h3 style="color: #64b5f6; margin-bottom: 15px;">Statistics</h3>
            <div class="stat"><span class="stat-label">Updates:</span><span class="stat-value" id="updates">0</span></div>
            <div class="stat"><span class="stat-label">Living:</span><span class="stat-value" id="living">0</span></div>
            <div class="stat"><span class="stat-label">Capacity:</span><span class="stat-value" id="capacity">0</span></div>
            <div class="stat"><span class="stat-label">Status:</span><span class="stat-value" id="status">Running</span></div>
            <div class="controls">
                <button id="pauseBtn" onclick="togglePause()">&#x23F8; Pause</button>
                <button id="injectBtn" onclick="injectOrganism()">&#x1F9EB; Inject Organism</button>
                <button class="danger" onclick="resetSimulation()">&#x21BB; Reset</button>
            </div>
            <div class="slider-group">
                <label>Speed: <span class="slider-value" id="speedValue">5</span> updates/tick</label>
                <input type="range" id="speedSlider" min="1" max="50" value="5" onchange="setSpeed(this.value)" oninput="document.getElementById('speedValue').textContent=this.value">
            </div>
            <div class="slider-group">
                <label>Grid Width: <span class="slider-value" id="widthValue">80</span></label>
                <input type="range" id="widthSlider" min="20" max="200" value="80" onchange="setGridSize()" oninput="document.getElementById('widthValue').textContent=this.value">
            </div>
            <div class="slider-group">
                <label>Grid Height: <span class="slider-value" id="heightValue">60</span></label>
                <input type="range" id="heightSlider" min="20" max="150" value="60" onchange="setGridSize()" oninput="document.getElementById('heightValue').textContent=this.value">
            </div>
            <div class="checkbox-group">
                <input type="checkbox" id="singleOrganism">
                <label for="singleOrganism">Start with single organism</label>
            </div>
            <div class="legend"><h4 style="color: #888; margin-bottom: 10px;">Legend</h4>
                <div class="legend-item"><div class="legend-color" style="background: rgb(30,60,140);"></div><span>Small genome (low merit)</span></div>
                <div class="legend-item"><div class="legend-color" style="background: rgb(220,90,60);"></div><span>Large genome (low merit)</span></div>
                <div class="legend-item"><div class="legend-color" style="background: rgb(65,220,100);"></div><span>Small genome + high merit</span></div>
                <div class="legend-item"><div class="legend-color" style="background: rgb(255,250,20);"></div><span>Large genome + high merit</span></div>
            </div>
            <div class="status"><p>Press <b>Space</b> to pause</p><p>Press <b>I</b> to inject | <b>R</b> to reset</p></div>
        </div>
    </div>
    <script>
        const canvas = document.getElementById("canvas");
        const ctx = canvas.getContext("2d");
        let paused = false, gridWidth = 80, gridHeight = 60;
        
        function getOrganismColor(org) {
            const size = org.size || 10, merit = org.merit || 0;
            const sizeRatio = Math.min(1, Math.max(0, (size - 10) / 90));  // 0=small, 1=large
            const meritFactor = merit > 0 ? Math.min(1, merit / 20) : 0;   // 0=low, 1=high
            
            // Base: dark blue (small) to red (large)
            let r = Math.floor(30 + 190 * sizeRatio);   // 30 -> 220
            let g = Math.floor(60 + 30 * sizeRatio);    // 60 -> 90
            let b = Math.floor(140 - 80 * sizeRatio);   // 140 -> 60
            
            // Merit adds yellow tint
            r = Math.min(255, r + Math.floor(35 * meritFactor));
            g = Math.min(255, g + Math.floor(160 * meritFactor));
            b = Math.max(0, b - Math.floor(40 * meritFactor));
            
            return `rgb(${r},${g},${b})`;
        }
        
        function render(data) {
            if (!data || data.error) return;
            gridWidth = data.width;
            gridHeight = data.height;
            const cellW = canvas.width / gridWidth;
            const cellH = canvas.height / gridHeight;
            
            // Clear to background
            ctx.fillStyle = "#1e2a4a";
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            
            // Draw only living organisms
            for (const org of data.organisms) {
                ctx.fillStyle = getOrganismColor(org);
                ctx.fillRect(org.x * cellW, org.y * cellH, cellW - 0.5, cellH - 0.5);
            }
        }
        
        async function fetchState() {
            try {
                const res = await fetch("/api/state");
                const data = await res.json();
                if (!data.error) {
                    document.getElementById("updates").textContent = data.updates.toLocaleString();
                    document.getElementById("living").textContent = data.living;
                    document.getElementById("capacity").textContent = data.width * data.height;
                    document.getElementById("status").textContent = data.paused ? "Paused" : "Running";
                    paused = data.paused;
                    document.getElementById("pauseBtn").textContent = paused ? "\u25b6 Resume" : "\u23f8 Pause";
                    document.getElementById("pauseBtn").classList.toggle("active", paused);
                    render(data);
                }
            } catch (e) { console.error("Fetch error:", e); }
        }
        
        async function togglePause() {
            await fetch("/api/pause");
            fetchState();
            document.activeElement.blur();  // Remove focus to prevent Space key double-toggle
        }
        
        async function injectOrganism() {
            const btn = document.getElementById("injectBtn");
            btn.textContent = "Injecting...";
            const res = await fetch("/api/inject");
            const data = await res.json();
            btn.textContent = data.success ? "\u2714 Injected!" : "\u2718 Failed";
            setTimeout(() => { btn.textContent = "\\uD83E\\uDDEB Inject Organism"; }, 1000);
            fetchState();
        }
        
        function getOrganismCount() {
            return document.getElementById('singleOrganism').checked ? 1 : 5;
        }
        
        async function resetSimulation() {
            if (confirm("Reset the simulation? All organisms will be lost.")) {
                await fetch("/api/reset?organisms=" + getOrganismCount());
                fetchState();
            }
        }
        
        async function setSpeed(value) {
            await fetch("/api/speed?value=" + value);
        }
        
        async function setGridSize() {
            const width = document.getElementById('widthSlider').value;
            const height = document.getElementById('heightSlider').value;
            if (confirm(`Resize grid to ${width}x${height}? This will reset the simulation.`)) {
                await fetch("/api/resize?width=" + width + "&height=" + height + "&organisms=" + getOrganismCount());
                fetchState();
            } else {
                // Revert sliders to current values
                document.getElementById('widthSlider').value = gridWidth;
                document.getElementById('widthValue').textContent = gridWidth;
                document.getElementById('heightSlider').value = gridHeight;
                document.getElementById('heightValue').textContent = gridHeight;
            }
        }
        
        document.addEventListener("keydown", (e) => {
            if (e.code === "Space") { e.preventDefault(); togglePause(); }
            else if (e.code === "KeyI") { injectOrganism(); }
            else if (e.code === "KeyR") { resetSimulation(); }
        });
        
        setInterval(fetchState, 150);  // Poll every 150ms (smoother)
        fetchState();
    </script>
</body>
</html>
"""


class PhysisHandler(SimpleHTTPRequestHandler):
    """HTTP request handler for Physis web interface."""

    def do_GET(self) -> None:
        try:
            self._handle_get()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # Client disconnected, ignore

    def _handle_get(self) -> None:
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode())
        elif self.path == "/api/state":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(get_grid_state()).encode())
        elif self.path == "/api/pause":
            PhysisState.paused = not PhysisState.paused
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"paused": PhysisState.paused}).encode())
        elif self.path == "/api/inject":
            success = False
            if PhysisState.sim:
                with PhysisState.lock:
                    try:
                        PhysisState.sim.inject_organism(
                            "physis/data/genebank/mar.short"
                        )
                        success = True
                    except Exception as e:
                        print(f"Inject failed: {e}")
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": success}).encode())
        elif self.path.startswith("/api/reset"):
            # Parse organisms count from query string
            try:
                if "organisms=" in self.path:
                    organisms = int(self.path.split("organisms=")[1].split("&")[0])
                    PhysisState.initial_organisms = max(1, min(20, organisms))
            except (IndexError, ValueError):
                pass
            with PhysisState.lock:
                init_simulation()
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True}).encode())
        elif self.path.startswith("/api/speed"):
            # Parse speed value from query string
            try:
                value = int(self.path.split("value=")[1].split("&")[0])
                PhysisState.updates_per_tick = max(1, min(50, value))
            except (IndexError, ValueError):
                pass
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps({"speed": PhysisState.updates_per_tick}).encode()
            )
        elif self.path.startswith("/api/resize"):
            # Parse width and height from query string
            try:
                parts = self.path.split("?")[1]
                params = dict(p.split("=") for p in parts.split("&"))
                new_width = max(20, min(200, int(params.get("width", 80))))
                new_height = max(20, min(150, int(params.get("height", 60))))
                organisms = max(1, min(20, int(params.get("organisms", 5))))
                PhysisState.width = new_width
                PhysisState.height = new_height
                PhysisState.initial_organisms = organisms
                with PhysisState.lock:
                    init_simulation()
                print(f"Resized grid to {new_width}x{new_height}")
            except Exception as e:
                print(f"Resize failed: {e}")
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(
                json.dumps(
                    {"width": PhysisState.width, "height": PhysisState.height}
                ).encode()
            )
        else:
            self.send_error(404)

    def log_message(self, format: str, *args: Any) -> None:
        pass


def run_server(
    host: str = "localhost",
    port: int = 8080,
    lattice_width: int = 80,
    lattice_height: int = 60,
    initial_organisms: int = 5,
) -> None:
    """Start the web visualization server."""
    print("Starting Physis Web Visualization...")
    print(f"Grid: {lattice_width}x{lattice_height}")

    # Store config for reset
    PhysisState.width = lattice_width
    PhysisState.height = lattice_height
    PhysisState.initial_organisms = initial_organisms

    # Initialize simulation
    init_simulation()

    # Start simulation thread
    PhysisState.running = True
    PhysisState.paused = False
    threading.Thread(target=simulation_loop, daemon=True).start()

    # Start HTTP server
    server = HTTPServer((host, port), PhysisHandler)
    print(f"\nOpen your browser to: http://{host}:{port}")
    print("Press Ctrl+C to stop\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        PhysisState.running = False
        server.shutdown()


if __name__ == "__main__":
    run_server()
