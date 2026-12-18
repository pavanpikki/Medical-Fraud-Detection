(() => {
  const root = document.documentElement;
  const themeKey = "medicare-integrity-theme";
  const setTheme = (theme) => {
    root.dataset.theme = theme;
    document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
      const icon = button.querySelector("i");
      const dark = theme === "dark";
      button.setAttribute("aria-pressed", String(dark));
      button.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
      if (icon) icon.className = `bi ${dark ? "bi-sun" : "bi-moon-stars"}`;
      const label = button.querySelector(".theme-label");
      if (label) label.textContent = dark ? "Light mode" : "Dark mode";
    });
    document.dispatchEvent(new CustomEvent("themechange", { detail: { theme } }));
  };

  let savedTheme;
  try {
    savedTheme = localStorage.getItem(themeKey);
  } catch (error) {
    savedTheme = null;
  }
  setTheme(savedTheme === "light" || savedTheme === "dark"
    ? savedTheme
    : (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));

  document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const nextTheme = root.dataset.theme === "dark" ? "light" : "dark";
      try {
        localStorage.setItem(themeKey, nextTheme);
      } catch (error) {
        // The current page still changes theme when storage is unavailable.
      }
      setTheme(nextTheme);
    });
  });

  const sidebar = document.getElementById("appSidebar");
  const backdrop = document.querySelector(".sidebar-backdrop");
  const closeSidebar = () => {
    if (!sidebar || !backdrop) return;
    sidebar.classList.remove("is-open");
    backdrop.classList.remove("is-visible");
    document.body.classList.remove("sidebar-open");
  };
  document.querySelector("[data-sidebar-toggle]")?.addEventListener("click", () => {
    if (!sidebar || !backdrop) return;
    sidebar.classList.add("is-open");
    backdrop.classList.add("is-visible");
    document.body.classList.add("sidebar-open");
  });
  document.querySelector("[data-sidebar-close]")?.addEventListener("click", closeSidebar);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeSidebar();
  });

  document.querySelectorAll("[data-password-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = document.getElementById(button.dataset.passwordToggle);
      if (!input) return;
      const visible = input.type === "password";
      input.type = visible ? "text" : "password";
      button.setAttribute("aria-label", visible ? "Hide password" : "Show password");
      const icon = button.querySelector("i");
      if (icon) icon.className = `bi ${visible ? "bi-eye-slash" : "bi-eye"}`;
    });
  });

  const passwordInput = document.querySelector("[data-password-strength-input]");
  if (passwordInput) {
    const bar = document.querySelector("[data-strength-bar]");
    const label = document.querySelector("[data-strength-label]");
    const rules = {
      length: (value) => value.length >= 10,
      upper: (value) => /[A-Z]/.test(value),
      lower: (value) => /[a-z]/.test(value),
      digit: (value) => /\d/.test(value),
      special: (value) => /[^A-Za-z0-9]/.test(value),
    };
    passwordInput.addEventListener("input", () => {
      const value = passwordInput.value;
      const passed = Object.entries(rules).filter(([name, test]) => {
        const valid = test(value);
        document.querySelector(`[data-rule="${name}"]`)?.classList.toggle("is-met", valid);
        return valid;
      }).length;
      if (bar) {
        bar.className = `strength-${passed}`;
      }
      if (label) label.textContent = passed === 5 ? "Strong password" : passed >= 3 ? "Good start — strengthen your password" : "Use at least 10 characters";
    });
  }

  document.querySelectorAll(".toast-message").forEach((toast) => {
    window.setTimeout(() => {
      toast.classList.add("toast-dismissed");
      window.setTimeout(() => toast.remove(), 220);
    }, 6500);
    toast.querySelector("[data-bs-dismiss]")?.addEventListener("click", () => toast.remove());
  });
})();
