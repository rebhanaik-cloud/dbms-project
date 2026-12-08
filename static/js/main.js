// Ask "are you sure?" before forms that cancel or delete something
document.querySelectorAll("form[data-confirm]").forEach(form => {
  form.addEventListener("submit", e => {
    if (!confirm(form.dataset.confirm)) e.preventDefault();
  });
});
