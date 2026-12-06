document.addEventListener("DOMContentLoaded", () => {
  const { apiFetch } = window.CornerCup;
  const form = document.getElementById("contact-form");
  const feedbackBox = document.getElementById("contact-feedback");
  const submitBtn = document.getElementById("contact-submit");

  const PHONE_RE = /^[+0-9 ()-]{7,25}$/;
  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  if (!form) return;

  function showAlert(type, text) {
    if (!feedbackBox) return;
    feedbackBox.className = `alert ${type === "success" ? "alert-success" : "alert-error"}`;
    feedbackBox.textContent = text;
    feedbackBox.hidden = false;
    feedbackBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function validatePayload(payload) {
    if (!payload.name || payload.name.length < 2 || payload.name.length > 140) {
      return "Please enter your name (at least 2 characters).";
    }
    if (!payload.email && !payload.phone) {
      return "Please enter an email address or phone number so we can reply.";
    }
    if (payload.email && (!EMAIL_RE.test(payload.email) || payload.email.length > 255)) {
      return "Please enter a valid email address.";
    }
    if (payload.phone) {
      const digits = payload.phone.replace(/\D/g, "");
      if (!PHONE_RE.test(payload.phone) || digits.length < 7 || digits.length > 15) {
        return "Please enter a valid phone number (7 to 15 digits).";
      }
    }
    if (!payload.message || payload.message.length < 5 || payload.message.length > 2000) {
      return "Please enter a short message (at least 5 characters).";
    }
    return null;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (feedbackBox) feedbackBox.hidden = true;

    const formData = new FormData(form);
    const payload = {
      name: String(formData.get("name") || "").trim(),
      email: String(formData.get("email") || "").trim() || null,
      phone: String(formData.get("phone") || "").trim() || null,
      message: String(formData.get("message") || "").trim(),
      website: String(formData.get("website") || "").trim() || null,
    };

    const validationError = validatePayload(payload);
    if (validationError) {
      showAlert("error", validationError);
      return;
    }

    submitBtn.disabled = true;
    const originalLabel = submitBtn.textContent;
    submitBtn.textContent = "Sending...";

    try {
      const result = await apiFetch("/api/v1/contact", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      showAlert("success", result.message);
      form.reset();
    } catch (err) {
      showAlert("error", err.message);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = originalLabel;
    }
  });
});
