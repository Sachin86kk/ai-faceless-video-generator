"use strict";
const $ = (id) => document.getElementById(id),
  canvas = $("view"),
  c = canvas.getContext("2d", { alpha: false });
let shots = [],
  index = 0,
  time = 0,
  running = false,
  recorder,
  ctx,
  bus,
  speakers,
  track,
  playing = [],
  timer,
  frame,
  activeVideo,
  download,
  interrupted = false;
const selected = () => shots[index],
  total = () => shots.reduce((a, s) => a + s.duration, 0),
  start = (i) => shots.slice(0, i).reduce((a, s) => a + s.duration, 0);
function notice(msg, sticky = false) {
  clearTimeout(timer);
  $("notice").hidden = false;
  $("notice").textContent = msg;
  if (!sticky) timer = setTimeout(() => ($("notice").hidden = true), 4800);
}
function shot(caption = "", media = null) {
  const theme = /space|star|moon|तारे|चाँद/i.test(caption)
    ? "Orbit"
    : /city|car|street|शहर/i.test(caption)
      ? "Metro"
      : /ocean|sea|water|समंदर/i.test(caption)
        ? "Sea"
        : /brand|launch|sale|product/i.test(caption)
          ? "Bloom"
          : "Alpine";
  return {
    caption,
    media,
    theme,
    move: media ? "Still" : "Push in",
    tint: "Original",
    position: "Bottom",
    duration: media?.duration ? Math.min(180, media.duration) : 4,
    trim: 0,
    muted: false,
  };
}
const colors = {
  Alpine: ["#477e87", "#ffdc99", "#ff9865", "#995458", "#563d50", "#132f38"],
  Sea: ["#5c8cac", "#ffc799", "#fa795c", "#4d82a1", "#225177", "#103853"],
  Metro: ["#454678", "#ffbc87", "#ff7854", "#aa5b62", "#55365a", "#191f40"],
  Orbit: ["#0d1639", "#8a6ccd", "#f8ac85", "#584781", "#353066", "#141438"],
  Bloom: ["#ad4459", "#ffba70", "#fdd083", "#eb7857", "#96384a", "#511b43"],
};
const noise = (n) => {
  const v = Math.sin(n * 343.43) * 10000;
  return v - Math.floor(v);
};
function art(theme, t) {
  const pal = colors[theme],
    sky = c.createLinearGradient(0, 0, 0, 480);
  sky.addColorStop(0, pal[0]);
  sky.addColorStop(0.8, pal[1]);
  sky.addColorStop(1, pal[2]);
  c.fillStyle = sky;
  c.fillRect(0, 0, 1280, 720);
  function disk(x, y, r, col) {
    c.fillStyle = col;
    c.beginPath();
    c.arc(x, y, r, 0, 7);
    c.fill();
  }
  function poly(points, col) {
    c.beginPath();
    points.forEach(([x, y]) => c.lineTo(x, y));
    c.closePath();
    c.fillStyle = col;
    c.fill();
  }
  const sun = theme === "Orbit" ? 646 : 760;
  for (const r of [168, 137, 105])
    disk(sun, 235 - t * 32, r, r === 105 ? "#fff2bb" : "#ffdf9d32");
  if (theme === "Orbit") {
    c.strokeStyle = "#fed4c9";
    c.lineWidth = 9;
    c.beginPath();
    c.ellipse(sun, 235 - t * 32, 197, 36, -0.35, 0, Math.PI * 2);
    c.stroke();
    for (let i = 1; i < 180; i++)
      disk(
        noise(i) * 1280,
        noise(i + 312) * 455,
        1 + Math.sin(i + t * 4),
        "white",
      );
  } else if (theme === "Bloom") {
    for (let i = 0; i < 16; i++)
      disk(
        noise(i) * 1280,
        noise(i + 72) * 820 - 110 * t,
        27 + noise(i + 120) * 105,
        pal[3 + (i % 3)] + "99",
      );
  } else {
    for (let i = 0; i < 28; i++) {
      c.fillStyle = "#fff5de42";
      c.fillRect(
        noise(i) * 1270 + t * 45,
        45 + noise(i + 81) * 210,
        25 + noise(42 + i) * 202,
        1 + (i % 6),
      );
    }
    for (let i = 0; i < 6; i++) {
      let x = 439 + i * 41 + 80 * t,
        y = 128 + Math.abs(i - 2) * 16 + 8 * Math.sin(i + t * 3);
      c.strokeStyle = pal[5];
      c.lineWidth = 3;
      c.beginPath();
      c.moveTo(x - 13, y - 5);
      c.quadraticCurveTo(x - 6, y - 5, x, y + 3);
      c.quadraticCurveTo(x + 6, y - 5, x + 13, y - 5);
      c.stroke();
    }
  }
  for (let k = 0; k < 3; k++) {
    const col = pal[3 + k],
      off = t * (k + 1) * 16;
    if (theme === "Metro") {
      for (let i = -1; i < 29; i++) {
        const x = i * 53 - off,
          y = 180 + k * 135 + noise(i + k * 91) * 200;
        c.fillStyle = col;
        c.fillRect(x, y, 56, 720);
        c.fillStyle = "#ffdb9799";
        for (let j = 0; j < 20; j++)
          if (noise(i * 27 + j) > 0.4)
            c.fillRect(
              x + 9 + (j % 3) * 14,
              y + 12 + Math.floor(j / 3) * 21,
              6,
              11,
            );
      }
    } else {
      let ridge = [[0, 720]];
      for (let x = 0; x <= 1280; x += 4) {
        const a = x + off,
          y =
            theme === "Sea"
              ? 416 + 93 * k + 14 * Math.sin(a / 66 + t * 4 + k)
              : 387 +
                133 * k +
                Math.sin(a / 103 + k * 7) * 58 -
                109 * Math.abs(Math.cos(a / 155 + k)) +
                19 * Math.sin(a / 29) +
                noise(x + k) * 9;
        ridge.push([x, y]);
      }
      poly([...ridge, [1280, 720]], col);
      if (theme === "Alpine" && k === 2)
        for (let i = 0; i < ridge.length - 1; i += 2) {
          const [x, y] = ridge[i + 1],
            h = (30 + noise(i + 81) * 96) * (0.35 + Math.abs(x - 640) / 600);
          for (let j = 0; j < 3; j++)
            poly(
              [
                [x, y - h + j * h * 0.26],
                [x - h * 0.16, y - h * 0.4 + j * h * 0.26],
                [x + h * 0.16, y - h * 0.4 + j * h * 0.26],
              ],
              col,
            );
        }
      if (theme === "Sea")
        for (let i = 0; i < 32; i++) {
          c.fillStyle = "#fffddc88";
          c.fillRect(
            760 + noise(i) * 180 - 90 + 12 * Math.sin(t * 7 + i),
            435 + k * 94 + i * 2,
            noise(i + 72) * 47,
            2,
          );
        }
    }
  }
}
function draw(s, u) {
  const w = canvas.width,
    h = canvas.height,
    scale = Math.max(w / 1280, h / 720),
    zoom =
      s.move === "Still" ? 1 : 1 + 0.1 * (s.move === "Push in" ? u : 1 - u);
  c.save();
  c.translate(w / 2, h / 2);
  c.scale(zoom, zoom);
  c.filter =
    { Warm: "sepia(.38)", Mono: "grayscale(1)", Vivid: "saturate(1.65)" }[
      s.tint
    ] || "none";
  if (s.media) {
    const m = s.media,
      W = m.videoWidth || m.width,
      H = m.videoHeight || m.height,
      f = Math.max(w / W, h / H);
    c.drawImage(m, (-W * f) / 2, (-H * f) / 2, W * f, H * f);
  } else {
    c.scale(scale, scale);
    c.translate(-640, -360);
    art(s.theme, u);
  }
  c.restore();
  if (!s.caption || s.position === "Off") return;
  let size = Math.min(w, h) * 0.069,
    lines = [];
  do {
    c.font = "bold " + size + "px Arial, sans-serif";
    lines = [""];
    for (const word of s.caption.match(/\S+\s*/gu) || []) {
      if (c.measureText(lines.at(-1) + word).width > w * 0.83 && lines.at(-1))
        lines.push("");
      for (const ch of word) {
        if (c.measureText(lines.at(-1) + ch).width > w * 0.86) lines.push("");
        lines[lines.length - 1] += ch;
      }
    }
    if (lines.length * size * 1.32 < h * 0.43) break;
    size -= 2;
  } while (size > 12);
  c.textAlign = "center";
  c.textBaseline = "middle";
  const step = size * 1.32,
    block = step * lines.length,
    cy =
      s.position === "Top"
        ? h * 0.09 + block / 2
        : s.position === "Center"
          ? h / 2
          : h * 0.9 - block / 2;
  lines.forEach((line, i) => {
    const y = cy + (i - (lines.length - 1) / 2) * step,
      txt = line.trim(),
      width = c.measureText(txt).width + size * 0.8;
    c.fillStyle = "#0f1d20ce";
    c.beginPath();
    c.roundRect((w - width) / 2, y - step / 2, width, step, 10);
    c.fill();
    c.fillStyle = "white";
    c.fillText(txt, w / 2, y + 2);
  });
}
function locate(t) {
  let i = 0;
  while (i < shots.length - 1 && t >= shots[i].duration) {
    t -= shots[i].duration;
    i++;
  }
  return [i, t];
}
function render() {
  const [i, dt] = locate(time),
    s = shots[i],
    m = s.media;
  if (activeVideo && activeVideo !== m) {
    activeVideo.pause();
    activeVideo = null;
  }
  if (m instanceof HTMLVideoElement) {
    const at = Math.min(m.duration - 0.001, s.trim + dt);
    if (!running || activeVideo !== m || Math.abs(m.currentTime - at) > 0.22) {
      if (Math.abs(m.currentTime - at) > 0.01) m.currentTime = at;
      if (running && activeVideo !== m)
        m.play().catch(() => notice("Clip playback failed. Check the format."));
      activeVideo = m;
    }
    m.muted = s.muted;
  }
  draw(s, dt / s.duration);
  $("seek").value = time;
  $("clock").textContent = time.toFixed(1) + " / " + total().toFixed(1) + "s";
}
function stop() {
  running = false;
  cancelAnimationFrame(frame);
  activeVideo?.pause();
  activeVideo = null;
  playing.forEach((n) => {
    n.stop();
    n.disconnect();
  });
  playing = [];
  $("play").textContent = "▶";
  if (recorder?.state === "recording") recorder.stop();
}
const fields = [
  "caption",
  "duration",
  "theme",
  "move",
  "tint",
  "position",
  "trim",
];
function refresh(i = index) {
  stop();
  index = i;
  time = start(i);
  const s = selected();
  $("strip").replaceChildren(
    ...shots.map((v, j) => {
      const b = document.createElement("button"),
        meta = document.createElement("small");
      meta.textContent =
        String(j + 1).padStart(2, "0") +
        " · " +
        v.duration.toFixed(1) +
        "s" +
        (v.voice ? " · VO" : "");
      b.append(meta, v.caption || v.media?.title || v.theme);
      b.classList.toggle("selected", j === i);
      b.onclick = () => refresh(j);
      return b;
    }),
  );
  for (const f of fields) $(f).value = s[f];
  $("theme").disabled = !!s.media;
  $("clip").hidden = $("silent").hidden = !(
    s.media instanceof HTMLVideoElement
  );
  $("muted").checked = s.muted;
  $("left").disabled = !i;
  $("right").disabled = i === shots.length - 1;
  $("del").disabled = shots.length === 1;
  $("seek").max = total();
  render();
}
for (const f of fields)
  $(f).onchange = () => {
    const s = selected();
    if (f === "caption" && s.voice) {
      delete s.voice;
      notice("Caption changed. Generate the voice again.");
    }
    s[f] = ["duration", "trim"].includes(f) ? Number($(f).value) : $(f).value;
    if (s.media?.duration)
      s.trim = Math.min(
        Math.max(0, s.trim),
        Math.max(0, s.media.duration - 0.5),
      );
    s.duration = Math.min(
      180,
      s.media?.duration - s.trim || 180,
      Math.max(0.5, s.duration),
    );
    refresh();
  };
$("muted").onchange = () => {
  selected().muted = $("muted").checked;
  render();
};
function add(s) {
  shots.splice(index + 1, 0, s);
  refresh(index + 1);
  $("strip").children[index].scrollIntoView({
    block: "nearest",
    inline: "nearest",
  });
}
$("copy").onclick = () => add({ ...selected() });
$("new").onclick = () => add(shot());
$("del").onclick = () => {
  shots.splice(index, 1);
  refresh(Math.min(index, shots.length - 1));
};
for (const [id, n] of [
  ["left", -1],
  ["right", 1],
])
  $(id).onclick = () => {
    shots.splice(index + n, 0, shots.splice(index, 1)[0]);
    refresh(index + n);
  };
$("ratio").onchange = () => {
  stop();
  [canvas.width, canvas.height] = {
    "16:9": [1280, 720],
    "9:16": [720, 1280],
    "1:1": [960, 960],
  }[$("ratio").value];
  canvas.classList.toggle("tall", canvas.height > canvas.width);
  render();
};
$("seek").oninput = (e) => {
  stop();
  time = Number(e.target.value);
  render();
};
document.querySelectorAll("[data-pane]").forEach(
  (b) =>
    (b.onclick = () => {
      document.querySelectorAll("[data-pane]").forEach((t) => {
        t.classList.toggle("active", t === b);
        $(t.dataset.pane).hidden = t !== b;
      });
    }),
);
function build() {
  const lines = $("lines")
    .value.split(/\n/)
    .map((l) => l.trim())
    .filter(Boolean);
  if (!lines.length || lines.some((l) => l.length > 450) || lines.length > 40)
    return notice("Use 1–40 lines, up to 450 characters each.");
  if (shots.length && !confirm("Replace the current shots with this script?"))
    return;
  shots = lines.map((l) => shot(l));
  refresh(0);
}
$("build").onclick = build;
$("travel").onclick = () =>
  ($("lines").value =
    "A sunrise in the mountains.\nA city just waking up.\nThe sea is calling.");
$("ad").onclick = () =>
  ($("lines").value =
    "Meet your new everyday essential.\nBuilt for life in the city.\nLaunch offer • Shop today");
$("hindi").onclick = () =>
  ($("lines").value =
    "पहाड़ों में सुबह हुई।\nशहर की गलियाँ जाग उठीं।\nऔर शाम को हम समंदर तक पहुँच गए।");
$("cast").onclick = () => {
  try {
    sessionStorage.setItem("castScript", $("lines").value);
    openDirector(true);
  } catch {
    notice("Enable browser storage to transfer the script.");
  }
};
build();
function audio() {
  if (!ctx) {
    ctx = new AudioContext();
    bus = ctx.createMediaStreamDestination();
    const silence = ctx.createConstantSource();
    silence.offset.value = 0;
    silence.connect(bus);
    silence.start();
    speakers = ctx.createGain();
    speakers.connect(ctx.destination);
  }
  ctx.resume();
  return ctx;
}
function schedule(buffer, startAt, len, volume = 1) {
  const node = ctx.createBufferSource(),
    gain = ctx.createGain();
  node.buffer = buffer;
  gain.gain.value = volume;
  node.connect(gain);
  gain.connect(bus);
  gain.connect(speakers);
  const offset = Math.max(0, time - startAt);
  if (offset < Math.min(len, buffer.duration)) {
    node.start(
      ctx.currentTime + Math.max(0, startAt - time),
      offset,
      len - offset,
    );
    playing.push(node);
  }
}
function play() {
  if (time >= total() - 0.01) time = 0;
  audio();
  running = true;
  $("play").textContent = "Ⅱ";
  if (track) schedule(track, 0, total(), Number($("volume").value) / 100);
  shots.forEach((s, i) => {
    if (s.voice) schedule(s.voice, start(i), s.duration);
    if (s.media instanceof HTMLVideoElement && !s.media.connected) {
      const src = ctx.createMediaElementSource(s.media);
      src.connect(bus);
      src.connect(speakers);
      s.media.connected = true;
    }
  });
  const base = performance.now() - time * 1000;
  function tick() {
    time = Math.min((performance.now() - base) / 1000, total());
    render();
    if (time >= total()) {
      stop();
      return;
    }
    frame = requestAnimationFrame(tick);
  }
  tick();
}
$("play").onclick = () => (running ? stop() : play());
async function media(file) {
  const isVideo = file.type.startsWith("video"),
    m = isVideo ? document.createElement("video") : new Image();
  m.title = file.name;
  if (isVideo) {
    m.playsInline = true;
    m.preload = "auto";
    m.onseeked = () => {
      if (!running && shots[locate(time)[0]].media === m) render();
    };
  }
  await new Promise((ok, bad) => {
    m[isVideo ? "onloadeddata" : "onload"] = ok;
    m.onerror = () => bad(Error("Unsupported media. Try JPEG, PNG or MP4."));
    m.src = URL.createObjectURL(file);
  });
  if (isVideo && (!Number.isFinite(m.duration) || m.duration <= 0))
    throw Error("Clip length unavailable.");
  return m;
}
$("import").onclick = () => $("files").click();
$("files").onchange = async (e) => {
  stop();
  $("export").disabled = true;
  for (const file of e.target.files) {
    try {
      add(shot("", await media(file)));
    } catch (err) {
      notice(err.message);
    }
  }
  $("export").disabled = false;
  e.target.value = "";
};
async function importClip(url) {
  const r = await fetch(url, { credentials: "same-origin" });
  if (!r.ok)
    throw Error("Could not open the clip. Download it and use Photo / Video.");
  const m = await media(
    new File([await r.blob()], "Video", { type: "video/mp4" }),
  );
  return shot("", m);
}
const clipId = new URLSearchParams(location.search).get("clip");
if (/^[a-f0-9]{32}$/.test(clipId)) {
  $("import").disabled = true;
  importClip("/api/jobs/" + clipId + "/video")
    .then((s) => {
      shots = [s];
      refresh(0);
      $("ratio").value =
        s.media.videoHeight > s.media.videoWidth
          ? "9:16"
          : s.media.videoHeight === s.media.videoWidth
            ? "1:1"
            : "16:9";
      $("ratio").onchange();
      notice("3D clip ready to edit.");
    })
    .catch((e) => notice(e.message))
    .finally(() => ($("import").disabled = false));
}
$("track").onchange = async (e) => {
  try {
    stop();
    track = await audio().decodeAudioData(
      await e.target.files[0].arrayBuffer(),
    );
    notice("Track added from the start.");
  } catch {
    notice("Choose a supported audio file.");
  }
};
$("clear").onclick = () => {
  stop();
  track = null;
  $("track").value = "";
};
$("mute").onclick = () => {
  delete selected().voice;
  refresh();
};
async function request(url, data) {
  const r = await fetch(
    url,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!r.ok)
    throw Error(
      (await r.json().catch(() => ({}))).error ||
        "Studio request failed (" + r.status + ")",
    );
  return r;
}
$("speak").onclick = async () => {
  stop();
  audio();
  const s = selected(),
    text = s.caption;
  if (!text.trim()) return notice("Write a caption first.");
  $("speak").disabled = true;
  notice("Creating voice…", true);
  try {
    const r = await request("/api/voice", {
      text,
      voice: $("actor").value,
      language: $("lang").value,
      speed: Number($("pace").value),
    });
    const voice = await ctx.decodeAudioData(await r.arrayBuffer());
    if (s.caption !== text || !shots.includes(s))
      throw Error("Shot changed. Try again.");
    s.voice = voice;
    s.duration = Math.min(s.media?.duration - s.trim || 180, voice.duration);
    refresh(shots.indexOf(s));
    notice(
      s.duration < voice.duration
        ? "Voice cropped to clip length."
        : "Voice ready. Press play.",
    );
  } catch (e) {
    notice(e.message);
  } finally {
    $("speak").disabled = false;
  }
};
function stamp(t) {
  return new Date(Math.round(t * 1000))
    .toISOString()
    .slice(11, 23)
    .replace(".", ",");
}
$("srt").onclick = () => {
  let count = 0,
    out = "";
  shots.forEach((s, i) => {
    if (s.caption)
      out +=
        ++count +
        "\n" +
        stamp(start(i)) +
        " --> " +
        stamp(start(i + 1)) +
        "\n" +
        s.caption +
        "\n\n";
  });
  if (!count) return notice("No captions yet.");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([out], { type: "text/plain" }));
  a.download = "ToonForge.srt";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
};
function unlock() {
  document.querySelector("main").inert = false;
  $("export").textContent = "Export video ↑";
  recorder = null;
  speakers.gain.value = 1;
}
$("export").onclick = () => {
  if (recorder) {
    interrupted = true;
    stop();
    return;
  }
  stop();
  time = 0;
  render();
  audio();
  try {
    const type = [
      "video/mp4;codecs=avc1.42E01F,mp4a.40.2",
      "video/webm;codecs=vp8,opus",
      "video/webm",
    ].find((t) => MediaRecorder.isTypeSupported(t));
    if (!type || !canvas.captureStream)
      throw Error("Try a recent Chrome or Safari for export.");
    const stream = canvas.captureStream(25),
      chunks = [];
    if (
      track ||
      shots.some(
        (s) => s.voice || (s.media instanceof HTMLVideoElement && !s.muted),
      )
    )
      stream.addTrack(bus.stream.getAudioTracks()[0]);
    recorder = new MediaRecorder(stream, {
      mimeType: type,
      videoBitsPerSecond: 4500000,
    });
    recorder.ondataavailable = (e) => {
      if (e.data.size) chunks.push(e.data);
    };
    recorder.onerror = () => {
      interrupted = true;
      stop();
    };
    recorder.onstop = () => {
      stream.getVideoTracks().forEach((t) => t.stop());
      unlock();
      $("notice").hidden = true;
      if (
        interrupted ||
        !chunks.length ||
        chunks.reduce((sum, b) => sum + b.size, 0) < 256
      )
        return notice("Export interrupted. Keep the tab open and try again.");
      if (download) URL.revokeObjectURL(download);
      const ext = type.includes("mp4") ? "mp4" : "webm";
      download = URL.createObjectURL(
        new Blob(chunks, { type: type.split(";")[0] }),
      );
      $("save").href = $("result").src = download;
      $("save").download = "ToonForge." + ext;
      $("save").textContent = "Download " + ext.toUpperCase() + " ↓";
      $("done").showModal();
    };
    interrupted = false;
    document.querySelector("main").inert = true;
    $("export").textContent = "Cancel export";
    speakers.gain.value = 0;
    notice("Exporting in real time. Keep this tab visible.", true);
    recorder.start();
    play();
  } catch (e) {
    interrupted = true;
    stop();
    unlock();
    notice(e.message);
  }
};
document.addEventListener("visibilitychange", () => {
  if (document.hidden && running) {
    interrupted = true;
    stop();
  }
});
$("close").onclick = () => $("done").close();
$("done").onclose = () => $("result").pause();
async function waitShot(id) {
  $("wan").disabled = true;
  try {
    for (let i = 0; i < 240; i++) {
      const result = await (await request("/api/shot/" + id)).json();
      $("queue").textContent = result.state;
      if (result.url) {
        $("raw").hidden = false;
        $("raw").href = result.url;
        sessionStorage.removeItem("wanJob");
        add(await importClip(result.url));
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, 5000));
    }
    throw Error("Still waiting. Reload to check the same request.");
  } catch (e) {
    $("queue").textContent = e.message;
  } finally {
    $("wan").disabled = false;
  }
}
if ($("wan")) {
  $("wan").onclick = async () => {
    if (!$("consent").checked || !$("prompt").value.trim())
      return notice("Enter a prompt and confirm the paid request.");
    $("wan").disabled = true;
    $("consent").checked = false;
    try {
      const file = $("ref").files[0];
      let image = "";
      if (file) {
        const img = await media(file),
          a = document.createElement("canvas"),
          f = Math.min(1, 1024 / Math.max(img.width, img.height));
        a.width = img.width * f;
        a.height = img.height * f;
        a.getContext("2d").drawImage(img, 0, 0, a.width, a.height);
        image = a.toDataURL("image/jpeg", 0.85);
      }
      const { id } = await (
        await request("/api/shot", {
          confirm: true,
          prompt: $("prompt").value + ", " + $("look").value,
          image,
          ratio: $("ratio").value,
        })
      ).json();
      sessionStorage.setItem("wanJob", id);
      await waitShot(id);
    } catch (e) {
      $("queue").textContent = e.message;
      $("wan").disabled = false;
    }
  };
  const pending = sessionStorage.getItem("wanJob");
  if (pending) waitShot(pending);
}
$("split").onclick = () => {
  stop();
  const [i, offset] = locate(time),
    s = shots[i];
  if (offset < 0.5 || s.duration - offset < 0.5)
    return notice("Move the playhead at least 0.5s from both ends of a shot.");
  if (s.voice)
    return notice(
      "Remove the voice before splitting. Narrate each part separately.",
    );
  const next = {
    ...s,
    duration: s.duration - offset,
    trim: s.media?.duration ? s.trim + offset : 0,
  };
  s.duration = offset;
  shots.splice(i + 1, 0, next);
  refresh(i + 1);
};
let mic;
$("mic").onclick = async () => {
  if (mic?.state === "recording") {
    mic.stop();
    return;
  }
  const s = selected();
  stop();
  let input;
  try {
    audio();
    $("mic").disabled = true;
    input = await navigator.mediaDevices.getUserMedia({ audio: true });
    mic = new MediaRecorder(input);
    const parts = [];
    mic.ondataavailable = (e) => parts.push(e.data);
    const limit = setTimeout(() => {
      if (mic.state === "recording") mic.stop();
    }, 180000);
    mic.onstop = async () => {
      clearTimeout(limit);
      input.getTracks().forEach((track) => track.stop());
      $("mic").textContent = "Record voice";
      $("export").disabled = false;
      try {
        const voice = await ctx.decodeAudioData(
          await new Blob(parts, { type: mic.mimeType }).arrayBuffer(),
        );
        if (!shots.includes(s)) return;
        s.voice = voice;
        s.duration = Math.min(
          180,
          s.media?.duration - s.trim || 180,
          voice.duration,
        );
        refresh(shots.indexOf(s));
        notice(
          s.duration < voice.duration
            ? "Voice trimmed to clip."
            : "Voice added to shot.",
        );
      } catch {
        notice("Could not read the recording. Try a longer take.");
      }
    };
    mic.start();
    $("export").disabled = true;
    $("mic").textContent = "Stop recording";
  } catch {
    input?.getTracks().forEach((track) => track.stop());
    notice("Microphone unavailable. Check permission or add an audio file.");
  } finally {
    $("mic").disabled = false;
  }
};

function openDirector(transfer=false){
 stop();
 const frame=$("director");
 if(!frame.hasAttribute("src")) frame.src="/characters?embedded=1";
 else if(transfer) frame.contentWindow.postMessage({type:"script",text:$("lines").value},location.origin);
 document.querySelector("main").hidden=true;
 $("stagePanel").hidden=false;
 $("switch3d").textContent="Back to Cutroom";
 $("export").hidden=true;
}
function closeDirector(){
 $("stagePanel").hidden=true; document.querySelector("main").hidden=false;
 $("switch3d").textContent="3D studio"; $("export").hidden=false;
}
$("switch3d").onclick=()=>$("stagePanel").hidden?openDirector():closeDirector();
window.addEventListener("message",async event=>{
 if(event.origin!==location.origin||event.source!==$("director").contentWindow)return;
 if(event.data?.type==="resize")$("director").style.height=Math.max(650,Number(event.data.height)||650)+"px";
 if(event.data?.type==="back")closeDirector();
 if(event.data?.type==="clip" && /^[a-f0-9]{32}$/.test(event.data.id)){
 try{const shot=await importClip("/api/jobs/"+event.data.id+"/video");closeDirector();add(shot)}catch(e){notice(e.message)}
 }
});
