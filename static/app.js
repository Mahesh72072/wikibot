// WIKIBOT website logic: send questions to the server, show answers + sources.
const $ = (id) => document.getElementById(id);   // shortcut: $("input") finds id="input"
const chat = $("chat"), messages = $("messages"), input = $("input"), send = $("send"), hero = $("hero");
const history = [];   // chat memory lives HERE, in the browser (remember Step 5.2)

// 1. Ask the server "are you alive?" and update the status badge
fetch("/api/health")
  .then((r) => r.json())
  .then(() => { $("status").classList.add("ok"); $("status-text").textContent = "Online"; })
  .catch(() => { $("status").classList.add("bad"); $("status-text").textContent = "Server offline"; });

// 2. SECURITY: turn < > & " ' into harmless text, so no one can inject HTML or scripts (XSS)
function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
// Only allow real https links
const safeUrl = (u) => (/^https:\/\//.test(u || "") ? escapeHtml(u) : "#");

// 3. Turn the AI's text into HTML: paragraphs, bullet lists, **bold** and clickable [1]
function render(text, sources) {
  const urls = Object.fromEntries(sources.map((s) => [s.n, s.url]));
  text = text.replace(/\[(\d+)\]\([^)]*\)/g, "[$1]");   // "[1](https://...)" → "[1]"
  const html = escapeHtml(text)                     // escape FIRST, then add our own safe tags
    .split(/\n{2,}/)                                 // blank line = new paragraph
    .map((block) => {
      const lines = block.split("\n");
      if (lines.every((l) => /^\s*[-*•]\s+/.test(l))) {          // every line starts with "- " → list
        return "<ul>" + lines.map((l) => `<li>${l.replace(/^\s*[-*•]\s+/, "")}</li>`).join("") + "</ul>";
      }
      return `<p>${lines.join("<br>")}</p>`;
    })
    .join("");
  return html
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")           // **bold**
    .replace(/\[(\d+)\]/g, (match, n) =>                         // [1] → link badge
      urls[n] ? `<a class="cite" href="${safeUrl(urls[n])}" target="_blank" rel="noopener">${n}</a>` : "");
}

// 4. Add a chat bubble to the page and return it (so we can fill it in later)
function addMessage(role, html) {
  hero.style.display = "none";                       // hide the welcome screen
  const el = document.createElement("div");
  el.className = `msg ${role}`;
  el.innerHTML = `<div class="avatar">${role === "user" ? "You" : "W"}</div><div class="bubble">${html}</div>`;
  messages.appendChild(el);
  chat.scrollTop = chat.scrollHeight;                // scroll to the newest message
  return el.querySelector(".bubble");
}

// 5. Source cards under the answer
function sourceCards(sources) {
  if (!sources.length) return "";
  return '<div class="sources">' + sources.map((s) => `
    <a class="source" href="${safeUrl(s.url)}" target="_blank" rel="noopener">
      <b><span>[${s.n}]</span>${escapeHtml(s.title)}</b>
      <small>en.wikipedia.org</small>
    </a>`).join("") + "</div>";
}

// 6. The main function: send a question, show the answer
async function ask(question) {
  question = question.trim();
  if (!question || send.disabled) return;            // ignore empty input or double clicks

  addMessage("user", escapeHtml(question));
  input.value = "";
  autosize();
  send.disabled = true;
  const bubble = addMessage("bot", '<div class="typing"><span></span><span></span><span></span></div>');

  try {
    const res = await fetch("/api/chat", {           // same request you made in /docs!
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: question, history: history.slice(-8) }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : "Something went wrong.");
    }
    bubble.innerHTML = render(data.answer, data.sources) + sourceCards(data.sources);
    history.push({ role: "user", content: question }, { role: "assistant", content: data.answer });
  } catch (err) {
    bubble.innerHTML = `<p>⚠️ ${escapeHtml(err.message || "Request failed.")}</p>`;
  } finally {
    send.disabled = false;                           // runs whether it worked or failed
    input.focus();
    chat.scrollTop = chat.scrollHeight;
  }
}

// 7. Grow the text box as you type
function autosize() {
  input.style.height = "auto";
  input.style.height = input.scrollHeight + "px";
}

// 8. Connect everything to user actions ("event listeners")
$("composer").addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });
input.addEventListener("input", autosize);
input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(input.value); }   // Enter sends, Shift+Enter = new line
});
document.querySelectorAll(".chip").forEach((chip) => chip.addEventListener("click", () => ask(chip.textContent)));
input.focus();