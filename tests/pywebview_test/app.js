// AP1.1 – Aufruf der Python-API über pywebview
//
// window.pywebview.api steht erst zur Verfügung, wenn pywebview das
// Ereignis "pywebviewready" ausgelöst hat. Bis dahin bleibt der Button
// deaktiviert.

const btn = document.getElementById("btn");
const status = document.getElementById("status");
const antwort = document.getElementById("antwort");

function apiBereit() {
  btn.disabled = false;
  status.textContent = "pywebview bereit – Python-API verfügbar.";
}

window.addEventListener("pywebviewready", apiBereit);

// Falls das Ereignis bereits vor dem Laden dieses Skripts ausgelöst wurde
if (window.pywebview && window.pywebview.api && window.pywebview.api.python_aufrufen) {
  apiBereit();
}

btn.addEventListener("click", async () => {
  antwort.className = "";
  antwort.textContent = "Rufe Python auf …";
  try {
    const text = await window.pywebview.api.python_aufrufen();
    antwort.textContent = text;
    antwort.className = "ok";
  } catch (fehler) {
    antwort.textContent = "Fehler: " + fehler;
    antwort.className = "fehler";
  }
});
