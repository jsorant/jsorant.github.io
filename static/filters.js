// Les filtres de la page Ressources : un thème et un type au plus, gardés dans l'adresse
// (/ressources/?theme=tdd&type=livre) pour qu'un filtre se partage en un lien.
// Sans ce script, la page affiche toutes les ressources.
(() => {
  const form = document.querySelector(".filters");
  const items = [...document.querySelectorAll(".resources > li")];
  const count = form.querySelector(".count");
  const empty = document.querySelector(".empty");
  const params = new URLSearchParams(location.search);
  const chosen = { theme: params.get("theme") || "", type: params.get("type") || "" };

  function render() {
    for (const group of form.querySelectorAll("[data-filter]")) {
      const kind = group.dataset.filter;
      if (!group.querySelector(`[data-value="${CSS.escape(chosen[kind])}"]`)) chosen[kind] = "";
      for (const button of group.querySelectorAll("button")) {
        button.setAttribute("aria-pressed", String(button.dataset.value === chosen[kind]));
      }
    }
    let shown = 0;
    for (const item of items) {
      const visible = (!chosen.theme || item.dataset.themes.split(" ").includes(chosen.theme))
        && (!chosen.type || item.dataset.type === chosen.type);
      item.hidden = !visible;
      if (visible) shown += 1;
    }
    count.textContent = shown === 1 ? "1 ressource" : `${shown} ressources`;
    count.hidden = shown === 0;
    empty.hidden = shown !== 0;
    const query = new URLSearchParams(Object.entries(chosen).filter(([, value]) => value)).toString();
    history.replaceState(null, "", query ? `?${query}` : location.pathname);
  }

  form.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    chosen[button.closest("[data-filter]").dataset.filter] = button.dataset.value;
    render();
  });
  empty.querySelector("button").addEventListener("click", () => {
    chosen.theme = "";
    chosen.type = "";
    render();
  });
  form.hidden = false;
  render();
})();
