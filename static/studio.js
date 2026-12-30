const $ = (id) => document.getElementById(id);
const script = $("script"),
  form = $("create"),
  button = $("generate"),
  video = $("video"),
  download = $("download");
const animals = Object.fromEntries(JSON.parse($("catalog").textContent));
const order = Object.keys(animals);
const names = {
  ...Object.fromEntries(order.map((k) => [k, animals[k].name])),
  buffalo: "Tara · Buffalo",
  guide: "Dev",
  explorer: "Mira",
  robot: "Pip",
};
const featured = [
  "buffalo",
  "lion",
  "elephant",
  "tiger",
  "rabbit",
  "panda",
  "monkey",
  "parrot",
  "cat",
  "guide",
  "explorer",
  "robot",
];
const catalog = [...featured, ...order.filter((k) => !featured.includes(k))];
let currentActor = "buffalo",
  expanded = false;
const cast = () => currentActor;
const groups = [
  ...new Set(order.map((k) => animals[k].group)),
  "Humans & robot",
];
for (const g of groups) $("group").add(new Option(g, g));
function portrait(el, k) {
  const index = order.indexOf(k);
  const rows = Math.ceil(order.length / 12);
  el.style.backgroundSize = "1200% " + rows * 100 + "%";
  el.style.backgroundPosition =
    ((index % 12) * 100) / 11 +
    "% " +
    (Math.floor(index / 12) * 100) / (rows - 1) +
    "%";
}
function renderCatalog() {
  const query = $("findActor").value.toLowerCase().trim().normalize("NFC");
  const group = $("group").value;
  const results = catalog.filter((k) => {
    const a = animals[k];
    const label = [
      k,
      names[k],
      a?.hindi,
      a?.alias,
      k === "elephant" ? "hathi" : "",
    ]
      .join(" ")
      .toLowerCase()
      .normalize("NFC");
    return (
      (!group || (a?.group || "Humans & robot") === group) &&
      label.includes(query)
    );
  });
  const filtering = Boolean(query || group);
  const shown = expanded || filtering ? results : results.slice(0, 8);
  if (!filtering && !expanded && !shown.includes(currentActor))
    shown[shown.length - 1] = currentActor;
  $("found").textContent = filtering
    ? results.length
      ? results.length + " results"
      : "No matches. Try a different name."
    : order.length + " animals · 2 humans · 1 robot";
  $("showCast").hidden = filtering;
  $("showCast").textContent = expanded
    ? "Show favourites"
    : "Browse all " + catalog.length + " ↓";
  $("selectedActor").textContent = "Selected · " + names[currentActor];
  const list = $("actors");
  list.replaceChildren();
  for (const k of shown) {
    const label = document.createElement("label");
    label.title = names[k] + (animals[k] ? " · " + animals[k].hindi : "");
    const radio = document.createElement("input");
    Object.assign(radio, {
      type: "radio",
      name: "actor",
      value: k,
      checked: k === currentActor,
    });
    radio.addEventListener("change", () => {
      currentActor = k;
      $("selectedActor").textContent = "Selected · " + names[k];
      refreshCast();
    });
    const frame = document.createElement("div");
    frame.className = "sprite";
    if (animals[k]) portrait(frame, k);
    else frame.style.backgroundImage = "url(/static/" + k + ".webp)";
    const title = document.createElement("strong");
    title.textContent = k === "buffalo" ? "Buffalo" : names[k];
    label.append(radio, frame, title);
    list.append(label);
  }
}
$("findActor").oninput = renderCatalog;
$("findActor").onkeydown = (e) => {
  if (e.key === "Enter") e.preventDefault();
};
$("group").onchange = renderCatalog;
$("showCast").onclick = () => {
  expanded = !expanded;
  renderCatalog();
  $("actors").scrollTop = 0;
};
$("clearCast").onclick = () => {
  $("findActor").value = "";
  $("group").value = "";
  expanded = false;
  renderCatalog();
};
renderCatalog();
const models = JSON.parse($("neural").dataset.voices);
const is3D = () => $("gpu").value === "3d";
const isRecorded = () => $("neural").value === "recording";
let previewURL;
function refreshCast(preferNeural = false) {
  const actor = cast();
  const useAtlas = Boolean(animals[actor]) && actor !== "buffalo";
  $("portrait").hidden = useAtlas;
  $("largeAnimal").hidden = !useAtlas;
  if (useAtlas) portrait($("largeAnimal"), actor);
  else $("portrait").src = "/static/" + actor + ".webp";
  $("slateName").textContent = names[actor];
  $("placeholder").classList.toggle("classic", !is3D());
  $("slateFormat").textContent = is3D()
    ? "3D  /  CAST PREVIEW"
    : "RENDER PREVIEW";
  form.classList.toggle("flat", !is3D());
  const available = models.includes(
    $("language").value + ":" + $("voice").value,
  );
  const select = $("neural");
  select.querySelector('[value="neural"]').disabled = !available;
  select.querySelector('[value="recording"]').disabled = !is3D();
  if ((isRecorded() && !is3D()) || (select.value === "neural" && !available))
    select.value = "cpu";
  if (preferNeural && available && !isRecorded()) select.value = "neural";
  const recorded = isRecorded();
  $("recording").hidden = !recorded;
  form.classList.toggle("recorded", recorded);
  $("voiceFile").required = recorded;
  for (const id of ["mode", "voice", "speed"]) $(id).disabled = recorded;
  if (recorded) $("mode").value = "script";
  $("voiceHint").textContent = recorded
    ? "Your track sets the pace. Choose the language of the recording."
    : select.value === "neural"
      ? "Local neural narration. Review your model’s license before publishing."
      : available
        ? "Basic voice is synthetic. Choose Piper for a more natural read."
        : "Basic voice is robotic. For natural speech use a voice track in 3D, or install a matching Piper model (see README).";
}
$("voiceFile").onchange = () => {
  if (previewURL) URL.revokeObjectURL(previewURL);
  $("listen").removeAttribute("src");
  const file = $("voiceFile").files[0];
  $("listen").hidden = !file;
  if (file) $("listen").src = previewURL = URL.createObjectURL(file);
};
for (const control of form.querySelectorAll("#neural,#gpu,#voice,#language"))
  control.addEventListener("change", () =>
    refreshCast(["voice", "language"].includes(control.id)),
  );
$("sync").oninput = () => {
  $("delay").textContent = $("sync").value + " ms";
};
$("resetSync").onclick = () => {
  $("sync").value = 0;
  $("sync").oninput();
};
refreshCast(true);

async function audioBody(file, payload) {
  if (!file || file.size > 25 * 1024 * 1024)
    throw Error("Choose a voice track up to 25 MB.");
  const AC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  if (!AC) throw Error("Use a browser with Web Audio support.");
  const decoder = new AC(1, 1, 24000);
  let clip;
  try {
    clip = await decoder.decodeAudioData(await file.arrayBuffer());
  } catch {
    throw Error("Cannot decode this file. Try a WAV or MP3 voice track.");
  }
  if (clip.duration > 180 || clip.duration < 0.34)
    throw Error("Use 0.34 to 180 seconds of speech.");
  const output = new AC(1, Math.round(clip.duration * 24000), 24000);
  const track = output.createBufferSource();
  track.buffer = clip;
  track.connect(output.destination);
  track.start();
  const samples = (await output.startRendering()).getChannelData(0);
  const pcm = new DataView(new ArrayBuffer(samples.length * 2));
  for (let i = 0; i < samples.length; i++)
    pcm.setInt16(
      i * 2,
      Math.round(Math.max(-1, Math.min(1, samples[i])) * 32767),
      true,
    );
  const data = new FormData();
  data.append("options", JSON.stringify(payload));
  data.append("pcm", new Blob([pcm.buffer]), "speech.pcm");
  return data;
}
const count = () => ($("count").textContent = script.value.length + " / 2200");
script.addEventListener("input", () => {
  count();
  clearEditor();
});
$("sample").addEventListener("click", () => {
  script.value =
    $("language").value === "English"
      ? "Can I tell you a secret? I found a little robot in the forest. I asked him to light up. Look at him dance!"
      : "सुनो, एक राज़ बताऊँ? कल रात मुझे जंगल में एक नन्हा सा रोबोट मिला। मैंने कहा, ज़रा अपनी बत्ती जलाओ। और देखो, वो तो खुशी से नाचने लगा!";
  count();
  clearEditor();
});
async function json(url, options) {
  const r = await fetch(url, options);
  let data;
  try {
    data = await r.json();
  } catch {
    throw Error("Server returned an unexpected response.");
  }
  if (!r.ok) throw Error(data.error || "Request failed: " + r.status);
  return data;
}
function showError(message) {
  $("stage").textContent = "Render unavailable";
  $("error").textContent = message;
  button.disabled = false;
}
let firstFrame;
function display(job) {
  const frames = /Rendering frame (\d+) of (\d+)/.exec(job.stage);
  $("estimate").textContent = "";
  if (frames) {
    const n = Number(frames[1]), total = Number(frames[2]);
    firstFrame ??= { n, time: Date.now() };
    if(n > firstFrame.n + 5) {
      const eta = (Date.now()-firstFrame.time)*(total-n)/(n-firstFrame.n);
      $("estimate").textContent = eta > 60000 ? "About " + Math.ceil(eta/60000) + " min left at this speed" : "Under a minute of frames left at this speed";
    }
  }
  $("stage").textContent = job.stage;
  $("percent").textContent = job.progress + "%";
  $("progress").value = job.progress;
  if (job.state === "failed") {
    showError(job.error);
    return true;
  }
  if (job.state === "ready") {
    video.src = job.video;
    $("remix").href = "/?clip=" + job.video.split("/")[3];
    $("remix").hidden = false;
    video.hidden = false;
    $("placeholder").hidden = true;
    download.href = job.video + "?download=1";
    download.hidden = false;
    $("meta").textContent =
      job.result.resolution +
      " • " +
      job.result.fps +
      " fps • " +
      job.result.duration +
      " seconds • MP4";
    for (const [i, s] of job.result.scenes.entries()) {
      const row = document.createElement("div");
      row.className = "scene";
      const title = document.createElement("small");
      title.textContent = "SCENE " + (i + 1) + " / " + s.theme.toUpperCase();
      row.append(title, document.createTextNode(s.text));
      $("scenes").append(row);
    }
    button.disabled = false;
    return true;
  }
  return false;
}
async function poll(id) {
  for (let failures = 0; ;) {
    try {
      const job = await json("/api/jobs/" + id);
      failures = 0;
      if (display(job)) {try {sessionStorage.removeItem("renderId")} catch {} return;}
    } catch (e) {
      if (++failures >= 5) {
        showError(e.message);
        return;
      }
    }
    await new Promise((r) => setTimeout(r, 1800));
  }
}
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  button.disabled = true;
  firstFrame = null; $("remix").hidden = true; video.pause();
  video.removeAttribute("src");
  video.load();
  video.hidden = true;
  download.hidden = true;
  $("placeholder").hidden = false;
  $("job").hidden = false;
  $("error").textContent = "";
  $("stage").textContent = "Submitting story";
  $("percent").textContent = "0%";
  $("progress").value = 0;
  $("meta").textContent = "";
  $("scenes").replaceChildren();
  try {
    const actor = cast();
    const payload = {
      script: script.value,
      visual: $("gpu").value,
      character: actor === "robot" ? "explorer" : actor,
      speaker: actor === "robot" ? "robot" : "hero",
      syncMs: Number($("sync").value),
      preview: $("quick").checked, draft: $("draft").checked,
      style: form.querySelector('input[name="style"]:checked').value,
      language: $("language").value,
      voice: $("voice").value,
      ratio: $("ratio").value,
      speed: Number($("speed").value),
      captions: $("captions").checked,
      music: $("music").checked,
      ai: $("mode").value === "ai",
      gpu: $("gpu").value === "gpu",
      neural: $("neural").value === "neural",
      scenes: $("editor").hidden ? null : readScenes(),
    };
    const recorded = isRecorded();
    const options = recorded
      ? {
          method: "POST",
          headers: { "X-ToonForge": "recording" },
          body: await audioBody($("voiceFile").files[0], payload),
        }
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        };
    const job = await json("/api/jobs", options);
    try {sessionStorage.setItem("renderId",job.id)} catch {}
    saveStory({ ...payload, recorded });
    await poll(job.id);
  } catch (e) {
    showError(e.message);
  }
});
function savedStories() {
  try {
    return JSON.parse(localStorage.getItem("toonforge-stories") || "[]");
  } catch {
    return [];
  }
}
function saveStory(payload) {
  try {
    localStorage.setItem(
      "toonforge-stories",
      JSON.stringify([payload, ...savedStories()].slice(0, 15)),
    );
    renderHistory();
  } catch {}
}
function renderHistory() {
  const box = $("history");
  box.replaceChildren();
  for (const [i, s] of savedStories().entries()) {
    const item = document.createElement("div");
    item.className = "scene";
    const b = document.createElement("button");
    b.type = "button";
    b.className = "link";
    b.textContent = s.script.slice(0, 90);
    b.onclick = () => {
      script.value = s.script;
      count();
      for (const k of ["language", "voice", "ratio", "speed"])
        if (s[k] != null) $(k).value = s[k];
      for (const k of ["music", "captions"]) $(k).checked = !!s[k];
      const style = [...form.querySelectorAll('input[name="style"]')].find(
        (x) => x.value === s.style,
      );
      if (style) style.checked = true;
      clearEditor();
      $("gpu").value = s.visual || (s.gpu ? "gpu" : "cpu");
      $("mode").value = s.ai ? "ai" : "script";
      const actor = s.speaker === "robot" ? "robot" : s.character;
      currentActor = catalog.includes(actor) ? actor : "buffalo";
      $("clearCast").click();
      $("quick").checked = s.preview ?? $("quick").defaultChecked;
      $("sync").value = s.syncMs || 0;
      $("sync").oninput();
      $("neural").value = s.recorded
        ? "recording"
        : s.neural
          ? "neural"
          : "cpu";
      $("voiceFile").value = "";
      $("voiceFile").onchange();
      refreshCast();
      if (s.scenes) {
        s.scenes.forEach(addScene);
        $("editor").hidden = false;
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
    const del = document.createElement("button");
    del.type = "button";
    del.className = "link";
    del.textContent = "Remove";
    del.style.marginLeft = "12px";
    del.onclick = () => {
      const rows = savedStories();
      rows.splice(i, 1);
      localStorage.setItem("toonforge-stories", JSON.stringify(rows));
      renderHistory();
    };
    item.append(b, del);
    box.append(item);
  }
}
renderHistory();

const themes = [
  "meadow",
  "forest",
  "village",
  "ocean",
  "city",
  "space",
  "mountain",
];
function clearEditor() {
  $("commandStatus").textContent = "";
  $("editor").hidden = true;
  $("timeline").replaceChildren();
}
function readScenes() {
  return [...$("timeline").children].map((row) => {
    const scene = {
      text: row.querySelector("textarea").value,
      theme: row.querySelector(".theme").value,
      action: row.querySelector(".action").value,
    };
    if (is3D()) {
      const actor = row.querySelector(".actor").value;
      if (actor !== "default") {
        scene.speaker = actor === "robot" ? "robot" : "hero";
        if (actor !== "robot") scene.character = actor;
      }
      const other = row.querySelector(".companion").value;
      if (other !== "auto") scene.companion = other;
      const lineVoice = row.querySelector(".lineVoice").value;
      if (!isRecorded() && lineVoice !== "default") scene.voice = lineVoice;
      scene.shot = row.querySelector(".shot").value;
      const lighting = row.querySelector(".light").value;
      if (lighting !== "default") scene.lighting = lighting;
      const cue = row.querySelector(".cue").value;
      if (cue !== "") scene.cueMs = Math.round(Number(cue) * 1000);
    }
    return scene;
  });
}
function picker(parent, label, values, value, cls) {
  const field = document.createElement("label");
  field.textContent = label;
  const select = document.createElement("select");
  select.className = cls;
  if (cls === "actor" || cls === "companion") {
    for (const v of values.filter((x) => !catalog.includes(x)))
      select.add(new Option(v, v));
    for (const g of groups) {
      const opt = document.createElement("optgroup");
      opt.label = g;
      for (const k of catalog
        .filter((x) => (animals[x]?.group || "Humans & robot") === g)
        .sort()) {
        opt.append(
          new Option(
            names[k] + (animals[k] ? " · " + animals[k].hindi : ""),
            k,
          ),
        );
      }
      select.append(opt);
    }
  } else for (const v of values) select.add(new Option(names[v] || v, v));
  select.value = value;
  field.append(select);
  parent.append(field);
}
function addScene(s) {
  if ($("timeline").children.length >= 18) return;
  const row = document.createElement("div");
  row.className = "timeline-row";
  const t = document.createElement("textarea");
  t.value = s.text;
  t.maxLength = 600;
  t.rows = 2;
  t.required = true;
  t.setAttribute("aria-label", "Spoken line");
  const controls = document.createElement("div");
  controls.className = "timeline-controls";
  picker(controls, "Setting", themes, s.theme || "meadow", "theme");
  picker(
    controls,
    "Movement",
    ["auto", "talk", "walk", "still"],
    s.action || "auto",
    "action",
  );
  const extra = document.createElement("div");
  extra.className = "three-controls direction";
  picker(
    extra,
    "On screen",
    ["default", "cup","kettle", ...Object.keys(names)],
    s.speaker === "robot" ? "robot" : s.character || "default",
    "actor",
  );
  picker(
    extra,
    "Listener",
    ["auto", "solo", "cup","kettle", ...catalog],
    s.companion || "auto",
    "companion",
  );
  picker(
    extra,
    "Line voice",
    ["default", "female", "male"],
    s.voice || "default",
    "lineVoice",
  );
  picker(
    extra,
    "Camera",
    ["auto", "close", "pair", "wide"],
    s.shot || "auto",
    "shot",
  );
  picker(
    extra,
    "Light",
    ["default", "storybook", "comic", "night"],
    s.lighting || "default",
    "light",
  );
  const time = document.createElement("label");
  time.textContent = "Robot cue (sec)";
  const cue = document.createElement("input");
  Object.assign(cue, {
    type: "number",
    min: 0,
    max: 180,
    step: 0.01,
    placeholder: "Auto",
    className: "cue",
  });
  if (s.cueMs != null) cue.value = s.cueMs / 1000;
  time.append(cue);
  extra.append(time);
  const del = document.createElement("button");
  del.type = "button";
  del.className = "link";
  del.textContent = "Delete";
  del.onclick = () => {
    row.remove();
    if (!$("timeline").children.length) clearEditor();
  };
  const up = document.createElement("button");
  up.type = "button";
  up.className = "link";
  up.textContent = "↑";
  up.title = "Move up";
  up.onclick = () => {
    if (row.previousElementSibling)
      row.parentNode.insertBefore(row, row.previousElementSibling);
  };
  controls.append(up, del);
  row.append(t, controls, extra);
  $("timeline").append(row);
}
$("plan").onclick = async () => {
  try {
    const r = await json("/api/storyboard", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ script: script.value }),
    });
    clearEditor();
    r.scenes.forEach(addScene);
    $("editor").hidden = false;
    $("commandStatus").textContent =
      "Choose a speaker and listener per line. Use pair for both faces, close for just the speaker. Robot light and dance cues start in seconds from the scene’s beginning.";
  } catch (e) {
    alert(e.message);
  }
};
$("addScene").onclick = () => addScene({ text: "", theme: "meadow" });
$("applyCommand").onclick = () => {
  const c = $("command").value.toLowerCase().trim();
  let status =
    "Command not supported. Try slow voice, mute music, enable subtitles or delete scene 2.";
  if (c === "slow voice" || c === "slower voice") {
    $("speed").value = "105";
    status = "Relaxed narration selected.";
  } else if (c === "mute music") {
    $("music").checked = false;
    status = "Music muted.";
  } else if (c === "enable subtitles") {
    $("captions").checked = true;
    status = "Subtitles enabled.";
  } else if (/^delete scene \d+$/.test(c)) {
    const i = Number(c.split(" ").pop()) - 1;
    const row = $("timeline").children[i];
    if (row && $("timeline").children.length > 1) {
      row.remove();
      status = "Scene deleted.";
    }
  }
  $("commandStatus").textContent = status;
};
// A named character in a script can be a narrator or a listener. Let the
// director opt in to matching and keep any deliberate casting decisions.
const normal = (s) =>
  s
    .normalize("NFC")
    .toLowerCase()
    .replace(/[^\p{L}\p{M}0-9]+/gu, " ")
    .trim();
const aliases = new Map();
for (const [k, a] of Object.entries(animals)) {
  for (const word of [a.name, a.alias, a.hindi]) aliases.set(normal(word), k);
}
for (const [word, key] of Object.entries({
  hathi: "elephant",
  sher: "lion",
  gai: "cow",
  billi: "cat",
  kutta: "dog",
  भैंस: "buffalo",
  भैंसा: "buffalo",
  गाय: "cow",
  बिल्ली: "cat",
  जिराफ़: "giraffe",
  हिरन: "deer",
  सांप: "snake",
  हाथी: "elephant",
  शेर: "lion",
}))
  aliases.set(normal(word), key);
function mentioned(text) {
  const words = normal(text).split(" "),
    cast = [];
  for (let i = 0; i < words.length; i++) {
    const pair = aliases.get(words[i] + " " + words[i + 1]);
    const name = pair || aliases.get(words[i]);
    if (name && !cast.includes(name)) cast.push(name);
    if (pair) i++;
  }
  return cast;
}
$("matchAnimals").onclick = () => {
  let updated = 0;
  for (const row of $("timeline").children) {
    const found = mentioned(row.querySelector("textarea").value);
    const actor = row.querySelector(".actor"),
      other = row.querySelector(".companion");
    if (found.length && actor.value === "default") {
      actor.value = found[0];
      if (other.value === "auto" && found.length > 1) other.value = found[1];
      updated++;
    }
  }
  $("commandStatus").textContent = updated
    ? updated +
      " scenes cast. Check the first animal as speaker and the second as listener."
    : "No new matches. Use a named animal on a line with the default speaker.";
};
$("ensemble").onclick = () => {
  const lines = [
    ["सुनो, एक राज़ बताऊँ?", "buffalo", "lion", "city", "pair"],
    ["कल रात मुझे जंगल में", "tiger", "solo", "forest", "close"],
    ["एक नन्हा सा रोबोट मिला।", "elephant", "robot", "forest", "auto"],
    ["मैंने कहा, ज़रा अपनी बत्ती जलाओ।", "rabbit", "robot", "forest", "auto"],
    ["और देखो, वो तो नाचने लगा!", "panda", "robot", "forest", "auto"],
  ];
  $("gpu").value = "3d";
  $("language").value = "Hindi";
  $("mode").value = "script";
  $("ratio").value = "9:16";
  $("music").checked = false;
  $("speed").value = "140";
  script.value = lines.map((line) => line[0]).join(" ");
  count();
  clearEditor();
  currentActor = "buffalo";
  $("clearCast").click();
  refreshCast(true);
  lines.forEach(([text, character, companion, theme, shot], i) =>
    addScene({
      text,
      character,
      companion,
      theme,
      shot,
      action: "talk",
      lighting: i ? "night" : "storybook",
    }),
  );
  $("editor").hidden = false;
  $("commandStatus").textContent =
    "Five editable shots. Pick a voice or add your reading of the script. Set robot cues for your recording if needed.";
};

$("quick").onchange=()=>{$("draft").disabled=!$("quick").checked};
$("quick").onchange();
try {
 const lines=sessionStorage.getItem("castScript");
 if(lines){script.value=lines;count();sessionStorage.removeItem("castScript")}
 const id=sessionStorage.getItem("renderId");
 if(/^[a-f0-9]{32}$/.test(id)){button.disabled=true;$("job").hidden=false;poll(id)}
} catch {}

$("duet").onclick=()=>{
 const lines=["किसने कहा कि मैं खाली हूँ?","तो फिर तुम्हारे अंदर क्या है?","तुम्हारी चाय के लिए जगह!"];
 script.value=lines.join(" "); count(); clearEditor();
 $("gpu").value="3d"; $("language").value="Hindi"; $("ratio").value="9:16"; $("mode").value="script"; $("music").checked=false;
 lines.forEach((text,i)=>addScene({text,character:i===1?"kettle":"cup",companion:i===1?"cup":"kettle",shot:i===2?"close":"pair",theme:"village",lighting:"comic",action:"talk",voice:i===1?"male":"female"}));
 $("editor").hidden=false;
};
if(window.parent!==window){
 const send=data=>parent.postMessage(data,location.origin);
 document.body.classList.add("embedded");
 new ResizeObserver(()=>send({type:"resize",height:document.body.offsetHeight+4})).observe(document.body);
 $("remix").onclick=e=>{e.preventDefault();send({type:"clip",id:new URL($("remix").href).searchParams.get("clip")})};
 window.addEventListener("message",e=>{if(e.origin===location.origin&&e.source===parent&&e.data?.type==="script"){script.value=e.data.text;count();clearEditor()}});
}


function buildNamedDialogue(){
 const lines=script.value.trim().split(/\n+/).map(line=>/^([^:：]{1,30})[:：]\s*(.+)$/.exec(line.trim()));
 if(!lines.length||lines.length>18||lines.some(line=>!line))return false;
 const castNames=new Map([["कप","cup"],["केतली","kettle"],["cup","cup"],["kettle","kettle"],["मीरा","explorer"],["देव","guide"]]);
 const actors=lines.map(line=>{const key=line[1].trim().toLowerCase();return castNames.get(key)||mentioned(key)[0]||(["guide","explorer","robot"].includes(key)?key:null)});
 if(actors.some(actor=>!actor))return false;
 const cast=[...new Set(actors)];
 if(cast.length>2)return false;
 clearEditor(); $("gpu").value="3d"; $("mode").value="script";
 lines.forEach((line,i)=>{const actor=actors[i],other=cast.find(name=>name!==actor)||"solo";
 addScene({text:line[2],character:actor==="robot"?"guide":actor,speaker:actor==="robot"?"robot":"hero",companion:other,theme:"village",action:"talk",shot:i%3===2?"close":"pair",voice:actor===cast[0]?"female":"male",lighting:"comic"})});
 $("editor").hidden=false;return true;
}
$("plan").addEventListener("click",event=>{if(buildNamedDialogue()){event.preventDefault();event.stopImmediatePropagation()}},true);
