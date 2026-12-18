document.querySelectorAll("[data-current-year]").forEach((element) => {
  element.textContent = String(new Date().getFullYear());
});

function showError(element, message = "") {
  element.textContent = message;
  element.hidden = !message;
}

function setBusy(button, busy, label) {
  if (busy) {
    button.dataset.originalText = button.textContent;
    button.textContent = label;
    button.disabled = true;
  } else {
    button.textContent = button.dataset.originalText || button.textContent;
    button.disabled = false;
  }
}

function renderAvatarChoices(container, avatars, selectedFilename = "") {
  container.replaceChildren();
  avatars.forEach((avatar, index) => {
    const url = new URL(avatar.url, window.location.origin);
    if (
      url.origin !== window.location.origin
      || !url.pathname.startsWith("/assets/profile-icons/")
    ) {
      return;
    }

    const label = document.createElement("label");
    label.className = "avatar-choice";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = "avatar_filename";
    input.value = avatar.filename;
    input.required = index === 0;
    input.checked = avatar.filename === selectedFilename || (!selectedFilename && index === 0);
    const image = document.createElement("img");
    image.src = url.pathname;
    image.alt = "";
    image.width = 52;
    image.height = 52;
    const caption = document.createElement("span");
    caption.textContent = `Avatar ${index + 1}`;
    label.append(input, image, caption);
    container.append(label);
  });
}

async function loadAvatarChoices(container, emptyMessage) {
  const result = await SupportDesk.apiRequest("/api/auth/avatars");
  renderAvatarChoices(container, result.avatars);
  if (result.avatars.length === 0) {
    const requiredMark = document.querySelector("#signup-avatar-required");
    const hint = document.querySelector("#signup-avatar-hint");
    if (requiredMark) requiredMark.hidden = true;
    if (hint) hint.textContent = "Avatar selection is optional when no PNG images are available.";
    emptyMessage.textContent =
      "No PNG avatars are available yet. Add PNGs to frontend/assets/profile-icons; your profile will use initials until then.";
    emptyMessage.hidden = false;
  }
  return result.avatars;
}

const signupForm = document.querySelector("#signup-form");
if (signupForm) {
  const error = document.querySelector("#signup-error");
  const avatarOptions = document.querySelector("#signup-avatar-options");
  const avatarMessage = document.querySelector("#signup-avatar-message");
  const submitButton = signupForm.querySelector('[type="submit"]');

  loadAvatarChoices(avatarOptions, avatarMessage).catch((requestError) => {
    showError(error, requestError.message);
  });
  SupportDesk.apiRequest("/api/auth/csrf").catch((requestError) => {
    showError(error, requestError.message);
  });

  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    showError(error);
    const values = Object.fromEntries(
      [...new FormData(signupForm)].map(([key, value]) => [key, String(value)])
    );
    if (values.password !== values.confirm_password) {
      showError(error, "The passwords do not match.");
      return;
    }
    const { confirm_password: _confirmPassword, ...account } = values;
    account.avatar_filename = account.avatar_filename || null;

    setBusy(submitButton, true, "Creating account…");
    try {
      await SupportDesk.apiRequest("/api/auth/signup", {
        method: "POST",
        body: JSON.stringify(account),
      });
      window.location.assign("/dashboard");
    } catch (requestError) {
      showError(error, requestError.message);
    } finally {
      setBusy(submitButton, false);
    }
  });
}

const loginForm = document.querySelector("#login-form");
if (loginForm) {
  const error = document.querySelector("#login-error");
  const submitButton = loginForm.querySelector('[type="submit"]');

  SupportDesk.apiRequest("/api/auth/csrf").catch((requestError) => {
    showError(error, requestError.message);
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    showError(error);
    const values = Object.fromEntries(
      [...new FormData(loginForm)].map(([key, value]) => [key, String(value)])
    );
    setBusy(submitButton, true, "Signing in…");
    try {
      await SupportDesk.apiRequest("/api/auth/login", {
        method: "POST",
        body: JSON.stringify(values),
      });
      window.location.assign("/dashboard");
    } catch (requestError) {
      showError(error, requestError.message);
    } finally {
      setBusy(submitButton, false);
    }
  });
}
