document.addEventListener("DOMContentLoaded", async () => {
  const { apiFetch, loadSettings, getPageUrl } = window.CornerCup;
  const form = document.getElementById("login-form");
  const emailInput = document.getElementById("login-email");
  const passwordInput = document.getElementById("login-password");
  const toggleBtn = document.getElementById("toggle-password");
  const errorBox = document.getElementById("login-error");
  const demoNote = document.getElementById("demo-login-note");
  const submitBtn = document.getElementById("login-submit");

  // Redirect if already authenticated (uses non-error session endpoint)
  try {
    const session = await apiFetch("/api/v1/auth/session");
    if (session && session.authenticated) {
      window.location.href = getPageUrl("/admin/dashboard");
      return;
    }
  } catch (_err) {
    // Ignore transient network errors and render login form
  }

  const settings = await loadSettings();
  if (settings && settings.demo_mode && demoNote) {
    demoNote.hidden = false;
    if (emailInput && !emailInput.value) {
      emailInput.placeholder = "admin@cornercup.demo";
    }
  }

  if (toggleBtn && passwordInput) {
    toggleBtn.addEventListener("click", () => {
      const showing = passwordInput.type === "text";
      passwordInput.type = showing ? "password" : "text";
      toggleBtn.textContent = showing ? "Show" : "Hide";
    });
  }

  if (!form) return;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (errorBox) errorBox.hidden = true;

    submitBtn.disabled = true;
    const originalText = submitBtn.textContent;
    submitBtn.textContent = "Signing in...";

    try {
      await apiFetch("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: emailInput.value.trim(),
          password: passwordInput.value,
        }),
      });
      window.location.href = getPageUrl("/admin/dashboard");
    } catch (err) {
      if (errorBox) {
        errorBox.textContent = err.message || "Invalid login credentials";
        errorBox.hidden = false;
      }
      submitBtn.disabled = false;
      submitBtn.textContent = originalText;
    }
  });
});
