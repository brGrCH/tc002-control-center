import { tr } from "./i18n.js";
import { uiIcon } from "./ui.js";
import { drawIconBitmap } from "./pixels.js";

const maxFrames = 16;
const frameDelays = [40, 2000];
const sizes = [6, 8, 12, 16];
const designerCell = 22;
const colors = ["#FFFFFF", "#FF5264", "#FFAA42", "#FFF16B", "#45EE88", "#4AEEE5", "#559CFF", "#C672FF", "#000000"];
const pixelHex = (pixel) => "#" + pixel.toString(16).padStart(6, "0");
const emptyFrame = (width, height, delay = 240) => ({ pixels: Array(width * height).fill(null), delay_ms: delay });
const button = (action, icon, label, fallback, extra = "") =>
  `<button type="button" class="with-icon" data-design-action="${action}" ${extra}>${uiIcon(icon, fallback)}<span>${label}</span></button>`;

export class IconDesigner {
  constructor(icon = null) {
    this.name = icon?.name || "";
    this.width = icon?.width || 8;
    this.height = icon?.height || 8;
    this.frames = icon ? structuredClone(icon.frames || [{ pixels: icon.pixels, delay_ms: 240 }]) :
      [emptyFrame(this.width, this.height)];
    this.selected = 0;
    this.color = "#FFFFFF";
    this.tool = "paint";
    this.cursor = [0, 0];
    this.undo = [];
    this.redo = [];
    this.playStart = performance.now();
  }

  mount(root, escape, callbacks) {
    this.root = root;
    this.callbacks = callbacks;
    const size = this.width + "×" + this.height;
    const dimensions = sizes.map((edge) => edge + "×" + edge);
    if (!dimensions.includes(size)) dimensions.push(size);
    root.innerHTML = `<div class="section-heading"><h2 id="dialog-title">${tr("Icon-Designer")}</h2>
      ${button("back", "arrow-left", tr("Zur Bibliothek"), "←")}</div>
      <div class="icon-designer-body"><div class="icon-workbench">
        <div class="section-buttons">
          ${button("paint", "pencil-outline", tr("Stift"), "✎", 'aria-pressed="true"')}
          ${button("erase", "eraser", tr("Radierer"), "⌫", 'aria-pressed="false"')}
          ${button("undo", "undo", tr("Rückgängig"), "↶")}
          ${button("redo", "redo", tr("Wiederholen"), "↷")}
        </div>
        <canvas data-design-canvas tabindex="0" aria-label="${tr("Pixelraster zum Zeichnen")}" aria-describedby="icon-draw-help"></canvas>
        <small id="icon-draw-help">${tr("Klicken oder ziehen. Mit Pfeiltasten bewegen und mit der Leertaste zeichnen.")}</small>
      </div><div class="form icon-designer-settings">
        <label>${tr("Name")}<input data-design-field="name" maxlength="80" value="${escape(this.name)}" placeholder="${tr("Eigenes Icon")}"></label>
        <label>${tr("Rastergrösse")}<select data-design-field="size">
          ${dimensions.map((option) => `<option value="${option}" ${size === option ? "selected" : ""}>${option} px</option>`).join("")}
        </select></label>
        <label>${tr("Zeichenfarbe")}<input data-design-field="color" type="color" value="#ffffff"></label>
        <div class="designer-swatches" role="group" aria-label="${tr("Zeichenfarbe")}">
          ${colors.map((color) => `<button type="button" data-design-action="swatch" data-color="${color}"
             aria-label="${color}" title="${color}" style="--swatch:${color}" aria-pressed="false"></button>`).join("")}
        </div>
        <div class="designer-playback"><span>${tr("Vorschau")}</span><canvas data-design-preview width="16" height="16" aria-hidden="true"></canvas></div>
      </div></div>
      <section class="icon-designer-frames">
        <div class="section-heading"><h3>${tr("Animationsbilder")}</h3><span data-design-count></span></div>
        <div class="designer-frame-list" role="group" aria-label="${tr("Animationsbilder")}"></div>
        <div class="designer-frame-tools">
          ${button("add", "plus", tr("Leeres Bild"), "+")}
          ${button("copy", "content-copy", tr("Bild duplizieren"), "⧉")}
          ${button("earlier", "arrow-left", tr("Bild nach links"), "←")}
          ${button("later", "arrow-right", tr("Bild nach rechts"), "→")}
          ${button("delete", "trash-can-outline", tr("Bild löschen"), "×")}
          <label>${tr("Bilddauer in ms")}<input data-design-field="delay" type="number" min="40" max="2000" step="10"></label>
        </div>
      </section>
      <div class="editor-actions">
        <p class="muted" data-design-message role="status"></p>
        ${button("store", "content-save-outline", tr("In Bibliothek speichern"), "◇")}
        ${button("use", "check", tr("Icon einsetzen"), "✓")}
      </div>`;
    root.querySelector('[data-design-action="use"]').classList.add("primary");
    this.canvas = root.querySelector("[data-design-canvas]");
    this.preview = root.querySelector("[data-design-preview]");
    root.addEventListener("click", (event) => {
      const action = event.target.closest("[data-design-action]");
      if (action && !action.disabled) this.act(action);
    });
    root.addEventListener("input", ({ target }) => {
      if (target.dataset.designField === "name") this.name = target.value;
      if (target.dataset.designField === "color") this.useColor(target.value);
    });
    root.addEventListener("change", ({ target }) => {
      if (target.dataset.designField === "size") this.resize(...target.value.split("×").map(Number));
      if (target.dataset.designField === "delay") {
        const value = target.valueAsNumber;
        if (Number.isFinite(value)) {
          const [min, max] = frameDelays;
          this.edit(() => { this.frames[this.selected].delay_ms = Math.max(min, Math.min(max, Math.round(value / 10) * 10)); });
        } else target.value = this.frames[this.selected].delay_ms;
      }
    });
    this.canvas.addEventListener("pointerdown", (event) => this.startStroke(event));
    this.canvas.addEventListener("pointermove", (event) => this.moveStroke(event));
    for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
      this.canvas.addEventListener(type, (event) => {
        if (this.stroke?.id === event.pointerId) this.finishStroke();
      });
    }
    this.canvas.addEventListener("keydown", (event) => this.onKey(event));
    this.canvas.addEventListener("focus", () => this.paintCanvas());
    this.canvas.addEventListener("blur", () => this.paintCanvas(false));
    this.renderFrames();
    this.canvas.focus({ preventScroll: true });
    const animate = (now) => {
      if (!root.isConnected) return;
      if (!document.hidden && this.frames.length > 1) this.paintPreview(now);
      requestAnimationFrame(animate);
    };
    requestAnimationFrame(animate);
  }

  snapshot() {
    return structuredClone({ width: this.width, height: this.height, frames: this.frames, selected: this.selected });
  }

  remember(before) {
    this.undo.push(before);
    if (this.undo.length > 30) this.undo.shift();
    this.redo = [];
  }

  edit(update) {
    const before = this.snapshot();
    update();
    this.remember(before);
    this.renderFrames();
  }

  restore(stack, opposite) {
    const snapshot = stack.pop();
    if (!snapshot) return;
    opposite.push(this.snapshot());
    Object.assign(this, snapshot);
    this.syncSize();
    this.renderFrames();
  }

  resize(width, height) {
    if (width === this.width && height === this.height) return;
    this.edit(() => {
      const left = Math.floor((width - this.width) / 2), top = Math.floor((height - this.height) / 2);
      this.frames = this.frames.map((frame) => {
        const next = emptyFrame(width, height, frame.delay_ms);
        frame.pixels.forEach((pixel, index) => {
          const x = index % this.width + left, y = Math.floor(index / this.width) + top;
          if (x >= 0 && y >= 0 && x < width && y < height) next.pixels[y * width + x] = pixel;
        });
        return next;
      });
      this.width = width;
      this.height = height;
      this.syncSize();
    });
  }

  syncSize() {
    this.clampCursor();
    this.root.querySelector('[data-design-field="size"]').value = this.width + "×" + this.height;
  }

  clampCursor() {
    this.cursor = [Math.min(this.width - 1, Math.max(0, this.cursor[0])),
      Math.min(this.height - 1, Math.max(0, this.cursor[1]))];
  }

  async act(button) {
    const action = button.dataset.designAction;
    if (action === "back") return this.callbacks.back();
    if (action === "swatch") return this.useColor(button.dataset.color);
    if (action === "paint" || action === "erase") {
      this.tool = action;
      this.updateButtons();
    } else if (action === "undo") this.restore(this.undo, this.redo);
    else if (action === "redo") this.restore(this.redo, this.undo);
    else if (action === "frame") {
      this.selected = Number(button.dataset.index);
      this.renderFrames();
    } else if (action === "add" || action === "copy") {
      this.edit(() => {
        const current = this.frames[this.selected];
        const added = action === "copy" ? structuredClone(current) : emptyFrame(this.width, this.height, current.delay_ms);
        this.frames.splice(++this.selected, 0, added);
      });
    } else if (action === "delete") {
      this.edit(() => {
        this.frames.splice(this.selected, 1);
        this.selected = Math.min(this.selected, this.frames.length - 1);
      });
    } else if (action === "earlier" || action === "later") {
      this.edit(() => {
        const [frame] = this.frames.splice(this.selected, 1);
        this.selected += action === "earlier" ? -1 : 1;
        this.frames.splice(this.selected, 0, frame);
      });
    } else if (action === "use" || action === "store") {
      const bitmap = this.bitmap();
      if (!bitmap || this.saving) return;
      const status = this.root.querySelector("[data-design-message]");
      this.saving = true;
      this.updateButtons();
      status.textContent = "";
      try {
        await this.callbacks[action](bitmap);
        if (action === "store") status.textContent = tr("Icon in der Bibliothek gespeichert.");
      } catch (error) {
        status.textContent = error.message || tr("Das Icon konnte nicht verarbeitet werden.");
      } finally {
        this.saving = false;
        this.updateButtons();
      }
    }
  }

  useColor(color) {
    this.color = color.toUpperCase();
    this.root.querySelector('[data-design-field="color"]').value = color.toLowerCase();
    this.tool = "paint";
    this.updateButtons();
  }

  bitmap() {
    const poster = this.frames.find((frame) => frame.pixels.some((pixel) => pixel !== null));
    if (!poster) return null;
    return { name: this.name.trim() || tr("Eigenes Icon"), width: this.width, height: this.height, pixels: [...poster.pixels], source: "",
      ...(this.frames.length > 1 ? { frames: structuredClone(this.frames) } : {}) };
  }

  point(event) {
    const bounds = this.canvas.getBoundingClientRect();
    this.cursor = [Math.floor((event.clientX - bounds.left) * this.width / bounds.width),
      Math.floor((event.clientY - bounds.top) * this.height / bounds.height)];
    this.clampCursor();
    return this.cursor;
  }

  startStroke(event) {
    if (event.button !== 0 || this.stroke) return;
    this.canvas.setPointerCapture(event.pointerId);
    this.canvas.focus({ preventScroll: true });
    const point = this.point(event);
    this.stroke = { id: event.pointerId, before: this.snapshot(), last: point, changed: false };
    this.paintStroke(point, point);
    event.preventDefault();
  }

  moveStroke(event) {
    if (this.stroke?.id !== event.pointerId) return;
    const point = this.point(event);
    this.paintStroke(this.stroke.last, point);
    this.stroke.last = point;
  }

  finishStroke() {
    if (!this.stroke) return;
    if (this.stroke.changed) this.remember(this.stroke.before);
    this.stroke = null;
    this.paintThumbnail(this.selected);
    this.updateButtons();
  }

  paintStroke([x, y], [endX, endY]) {
    const pixels = this.frames[this.selected].pixels;
    const value = this.tool === "erase" ? null : Number.parseInt(this.color.slice(1), 16);
    const dx = Math.abs(endX - x), dy = -Math.abs(endY - y), sx = x < endX ? 1 : -1, sy = y < endY ? 1 : -1;
    let error = dx + dy;
    while (true) {
      const index = y * this.width + x;
      if (pixels[index] !== value) {
        pixels[index] = value;
        if (this.stroke) this.stroke.changed = true;
      }
      if (x === endX && y === endY) break;
      const next = 2 * error;
      if (next >= dy) { error += dy; x += sx; }
      if (next <= dx) { error += dx; y += sy; }
    }
    this.paintCanvas();
    this.paintPreview(performance.now());
  }

  onKey(event) {
    const moves = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
    const move = moves[event.key];
    const key = event.key.toLowerCase();
    if ((event.ctrlKey || event.metaKey) && ["z", "y"].includes(key)) {
      event.preventDefault();
      const redo = key === "y" || event.shiftKey;
      this.restore(redo ? this.redo : this.undo, redo ? this.undo : this.redo);
    } else if (move) {
      event.preventDefault();
      this.cursor = this.cursor.map((value, axis) => value + move[axis]);
      this.clampCursor();
      this.paintCanvas();
    } else if (event.key === " " || event.key === "Enter") {
      event.preventDefault();
      this.edit(() => this.paintStroke(this.cursor, this.cursor));
    }
  }

  renderFrames() {
    this.playStart = performance.now();
    this.canvas.width = this.width * designerCell;
    this.canvas.height = this.height * designerCell;
    const focused = this.root.getRootNode().activeElement?.dataset.designAction === "frame";
    this.root.querySelector(".designer-frame-list").innerHTML = this.frames.map((_, index) =>
      `<button type="button" data-design-action="frame" data-index="${index}" aria-pressed="${index === this.selected}"
        aria-label="${tr("Animationsbild {0}", index + 1)}"><canvas width="${this.width}" height="${this.height}" aria-hidden="true"></canvas><span>${index + 1}</span></button>`).join("");
    if (focused) this.root.querySelector('[data-design-action="frame"][aria-pressed="true"]').focus({ preventScroll: true });
    this.frames.forEach((_, index) => this.paintThumbnail(index));
    this.root.querySelector("[data-design-count]").textContent = this.frames.length + " / " + maxFrames;
    const delay = this.root.querySelector('[data-design-field="delay"]');
    delay.value = this.frames[this.selected].delay_ms;
    delay.disabled = this.frames.length === 1;
    this.paintCanvas();
    this.paintPreview(this.playStart);
    this.updateButtons();
  }

  paintThumbnail(index) {
    const canvas = this.root.querySelector(`[data-design-action="frame"][data-index="${index}"] canvas`);
    const context = canvas.getContext("2d");
    context.clearRect(0, 0, canvas.width, canvas.height);
    this.frames[index].pixels.forEach((pixel, offset) => {
      if (pixel === null) return;
      context.fillStyle = pixelHex(pixel);
      context.fillRect(offset % this.width, Math.floor(offset / this.width), 1, 1);
    });
  }

  paintCanvas(cursor = this.root.getRootNode().activeElement === this.canvas) {
    const cell = designerCell;
    const context = this.canvas.getContext("2d");
    this.frames[this.selected].pixels.forEach((pixel, index) => {
      const x = index % this.width, y = Math.floor(index / this.width);
      context.fillStyle = pixel === null ? ((x + y) % 2 ? "#252E38" : "#353E49") : pixelHex(pixel);
      context.fillRect(x * cell, y * cell, cell, cell);
      context.strokeStyle = "#8C9CAC65";
      context.strokeRect(x * cell + .5, y * cell + .5, cell - 1, cell - 1);
    });
    if (cursor) {
      const [x, y] = this.cursor.map((value) => value * cell);
      context.strokeStyle = "#000000";
      context.strokeRect(x + 1.5, y + 1.5, cell - 3, cell - 3);
      context.strokeStyle = "#FFFFFF";
      context.strokeRect(x + 2.5, y + 2.5, cell - 5, cell - 5);
    }
  }

  paintPreview(now) {
    const context = this.preview.getContext("2d");
    context.clearRect(0, 0, 16, 16);
    const first = this.frames[0];
    drawIconBitmap(context, { width: this.width, height: this.height, pixels: first.pixels,
      ...(this.frames.length > 1 ? { frames: this.frames } : {}) }, [0, 0, 16, 16], null,
    Math.max(this.width, this.height), Math.max(0, now - this.playStart));
  }

  updateButtons() {
    const visible = this.frames.some((frame) => frame.pixels.some((pixel) => pixel !== null));
    const disabled = { undo: !this.undo.length, redo: !this.redo.length, add: this.frames.length >= maxFrames,
      copy: this.frames.length >= maxFrames, delete: this.frames.length <= 1, earlier: this.selected === 0,
      later: this.selected === this.frames.length - 1, use: !visible || this.saving, store: !visible || this.saving };
    for (const button of this.root.querySelectorAll("[data-design-action]")) {
      const action = button.dataset.designAction;
      if (Object.hasOwn(disabled, action)) button.disabled = Boolean(disabled[action]);
      if (action === "paint" || action === "erase") button.setAttribute("aria-pressed", String(action === this.tool));
      if (action === "swatch") button.setAttribute("aria-pressed", String(this.tool === "paint" && button.dataset.color === this.color));
    }
  }
}
