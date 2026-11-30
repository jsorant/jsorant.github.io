// Les boutons « Copier » des commandes `git clone`. Sans ce script, ils restent cachés
// et la commande se sélectionne à la main.
(() => {
  if (!navigator.clipboard) return;
  for (const button of document.querySelectorAll("button.copy")) {
    button.hidden = false;
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        button.textContent = "Copié !";
      } catch {
        // Presse-papiers refusé : la commande est sélectionnée, prête pour Ctrl+C.
        getSelection().selectAllChildren(button.previousElementSibling);
        button.textContent = "Sélectionné";
      }
      setTimeout(() => (button.textContent = "Copier"), 1500);
    });
  }
})();
