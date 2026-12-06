document.addEventListener("DOMContentLoaded", () => {
  const { apiFetch } = window.CornerCup;
  const form = document.getElementById("reservation-form");
  const dateInput = document.getElementById("res-date");
  const timeInput = document.getElementById("res-time");
  const feedbackBox = document.getElementById("reservation-feedback");
  const submitBtn = document.getElementById("reservation-submit");

  const PHONE_RE = /^[+0-9 ()-]{7,25}$/;
  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  function formatLocalDate(dateObj) {
    const yyyy = dateObj.getFullYear();
    const mm = String(dateObj.getMonth() + 1).padStart(2, "0");
    const dd = String(dateObj.getDate()).padStart(2, "0");
    return `${yyyy}-${mm}-${dd}`;
  }

  function formatLocalTime(dateObj) {
    const hh = String(dateObj.getHours()).padStart(2, "0");
    const min = String(dateObj.getMinutes()).padStart(2, "0");
    return `${hh}:${min}`;
  }

  function applyDefaultDateTime() {
    const now = new Date();
    const todayStr = formatLocalDate(now);
    const defaultDate = now.getHours() >= 19
      ? formatLocalDate(new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1))
      : todayStr;

    if (dateInput) {
      dateInput.min = todayStr;
      dateInput.value = defaultDate;
    }
    if (timeInput) {
      timeInput.value = "19:30";
    }
  }

  applyDefaultDateTime();

  if (!form) return;

  function showAlert(type, text) {
    if (!feedbackBox) return;
    feedbackBox.className = `alert ${type === "success" ? "alert-success" : "alert-error"}`;
    feedbackBox.textContent = text;
    feedbackBox.hidden = false;
    feedbackBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function validatePayload(payload, rawGuestCount) {
    if (!payload.customer_name || payload.customer_name.length < 2 || payload.customer_name.length > 140) {
      return "Please enter your full name (at least 2 characters).";
    }
    const phoneDigits = payload.phone.replace(/\D/g, "");
    if (!PHONE_RE.test(payload.phone) || phoneDigits.length < 7 || phoneDigits.length > 15) {
      return "Please enter a valid phone number (7 to 15 digits).";
    }
    if (payload.email && (!EMAIL_RE.test(payload.email) || payload.email.length > 255)) {
      return "Please enter a valid email address.";
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(payload.reservation_date)) {
      return "Please select a valid reservation date.";
    }
    if (!/^\d{2}:\d{2}/.test(payload.reservation_time)) {
      return "Please select a valid reservation time.";
    }

    const now = new Date();
    const todayStr = formatLocalDate(now);
    if (payload.reservation_date < todayStr) {
      return "Reservation date cannot be in the past.";
    }
    if (payload.reservation_date === todayStr && payload.reservation_time.slice(0, 5) <= formatLocalTime(now)) {
      return "Reservation time for today must be in the future.";
    }
    if (!/^\d+$/.test(rawGuestCount) || payload.guest_count < 1 || payload.guest_count > 20) {
      return "Guest count must be a whole number between 1 and 20 guests.";
    }
    if (payload.special_request && payload.special_request.length > 600) {
      return "Special request must be 600 characters or fewer.";
    }
    return null;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (feedbackBox) feedbackBox.hidden = true;

    const formData = new FormData(form);
    const rawGuestCount = String(formData.get("guest_count") || "").trim();
    const payload = {
      customer_name: String(formData.get("customer_name") || "").trim(),
      phone: String(formData.get("phone") || "").trim(),
      email: String(formData.get("email") || "").trim() || null,
      reservation_date: String(formData.get("reservation_date") || "").trim(),
      reservation_time: String(formData.get("reservation_time") || "").trim(),
      guest_count: Number(rawGuestCount),
      special_request: String(formData.get("special_request") || "").trim() || null,
      website: String(formData.get("website") || "").trim() || null,
    };

    const validationError = validatePayload(payload, rawGuestCount);
    if (validationError) {
      showAlert("error", validationError);
      return;
    }

    submitBtn.disabled = true;
    const originalLabel = submitBtn.textContent;
    submitBtn.textContent = "Sending request...";

    try {
      const result = await apiFetch("/api/v1/reservations", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      showAlert(
        "success",
        `${result.message} (Reference #${result.reservation_id} — Status: Pending confirmation)`
      );
      form.reset();
      applyDefaultDateTime();
    } catch (err) {
      showAlert("error", err.message);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = originalLabel;
    }
  });
});
