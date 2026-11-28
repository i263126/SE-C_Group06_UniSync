/* Script for the Debate Society Join page (i263131) */
(() => {
  "use strict";

  const STORAGE_KEY = "debate_join_i263131";
  const CURRENT_USER_KEY = "unisync_current_user";
  const NAME_PATTERN = /^[A-Za-z\s.'-]+$/;

  // Read the join choices array added by js/debate-data_i263131.js.
  function getJoinChoices() {
    if (!Array.isArray(window.UniSyncDebateJoinChoices)) {
      return [];
    }

    return window.UniSyncDebateJoinChoices.filter(
      (item) =>
        item &&
        typeof item.value === "string" &&
        item.value.trim() !== "" &&
        typeof item.label === "string" &&
        item.label.trim() !== ""
    );
  }

  // Try to read the signed-in user's name from shared helpers or localStorage.
  function getSignedInUserName() {
    if (window.UniSyncStore && typeof window.UniSyncStore.getCurrentUser === "function") {
      try {
        const user = window.UniSyncStore.getCurrentUser();
        if (user && typeof user.name === "string" && user.name.trim() !== "") {
          return user.name.trim();
        }
      } catch (_error) {
        // Ignore shared store errors and try fallback.
      }
    }

    try {
      const raw = window.localStorage.getItem(CURRENT_USER_KEY);
      if (!raw) {
        return "";
      }
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed.name === "string" ? parsed.name.trim() : "";
    } catch (_error) {
      return "";
    }
  }

  // Load saved join requests safely from localStorage inside try/catch.
  function loadSavedRequests() {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        return [];
      }
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (_error) {
      return [];
    }
  }

  // Save the join requests array to localStorage inside try/catch.
  function saveRequestsList(requests) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(requests));
      return true;
    } catch (_error) {
      return false;
    }
  }

  // Fill the #join-choice dropdown from the data array without HTML injection.
  function populateChoiceSelect(selectEl, choices) {
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Choose one";

    const options = [placeholder];
    for (const item of choices) {
      const option = document.createElement("option");
      option.value = item.value.trim();
      option.textContent = item.label.trim();
      options.push(option);
    }

    selectEl.replaceChildren(...options);
  }

  // Validate the Name field: required, 2-100 chars, allowed characters only.
  function validateName(rawValue) {
    const trimmed = String(rawValue || "").trim();

    if (trimmed.length === 0) {
      return { valid: false, value: trimmed, message: "Enter your name." };
    }
    if (trimmed.length < 2 || trimmed.length > 100) {
      return {
        valid: false,
        value: trimmed,
        message: "Name must be between 2 and 100 characters."
      };
    }
    if (!NAME_PATTERN.test(trimmed)) {
      return {
        valid: false,
        value: trimmed,
        message: "Name may only contain letters, spaces, dots, hyphens and apostrophes."
      };
    }

    return { valid: true, value: trimmed, message: "" };
  }

  // Validate the Choice dropdown against the loaded data options.
  function validateChoice(rawValue, choices) {
    const value = String(rawValue || "").trim();
    const isValid = choices.some((item) => item.value.trim() === value);

    if (!isValid) {
      return { valid: false, value: "", message: "Choose what you would like to try." };
    }

    return { valid: true, value, message: "" };
  }

  // Show or clear an accessible error message under a field.
  function setFieldError(fieldEl, errorEl, message) {
    fieldEl.setAttribute("aria-describedby", errorEl.id);

    if (message) {
      fieldEl.setAttribute("aria-invalid", "true");
      errorEl.textContent = message;
      errorEl.hidden = false;
    } else {
      fieldEl.setAttribute("aria-invalid", "false");
      errorEl.textContent = "";
      errorEl.hidden = true;
    }
  }

  // Show or hide a general form message (error or success).
  function setBannerMessage(el, message) {
    if (message) {
      el.textContent = message;
      el.hidden = false;
    } else {
      el.textContent = "";
      el.hidden = true;
    }
  }

  // Format an ISO timestamp into a short readable date and time.
  function formatSavedDate(isoText) {
    const parsed = new Date(isoText);
    if (Number.isNaN(parsed.getTime())) {
      return "Date unavailable";
    }

    return new Intl.DateTimeFormat("en-GB", {
      dateStyle: "medium",
      timeStyle: "short"
    }).format(parsed);
  }

  // Look up the readable choice label for a saved choice value.
  function getChoiceLabel(choiceValue, choices, fallbackLabel) {
    const match = choices.find((item) => item.value === choiceValue);
    if (match) {
      return match.label;
    }
    return typeof fallbackLabel === "string" && fallbackLabel.trim() !== ""
      ? fallbackLabel.trim()
      : String(choiceValue || "");
  }

  // Build the saved requests list section under the form using safe DOM nodes.
  function createSavedRequestsSection() {
    const wrapper = document.createElement("div");
    wrapper.id = "saved-requests";

    const heading = document.createElement("h2");
    heading.className = "panel-title";
    heading.textContent = "Your join requests";

    const content = document.createElement("div");
    wrapper.append(heading, content);

    return { wrapper, content };
  }

  // Render either the empty message or the list of saved join requests.
  function renderSavedRequests(container, choices, signedInName) {
    const allRequests = loadSavedRequests();
    const personRequests = signedInName
      ? allRequests.filter(
          (item) =>
            item &&
            typeof item.name === "string" &&
            item.name.trim().toLowerCase() === signedInName.toLowerCase()
        )
      : allRequests;

    const validRequests = personRequests.filter(
      (item) =>
        item &&
        typeof item === "object" &&
        typeof item.name === "string" &&
        typeof item.choice === "string" &&
        item.choice.trim() !== ""
    );

    if (validRequests.length === 0) {
      const emptyMsg = document.createElement("p");
      emptyMsg.textContent = "You have not sent a join request yet.";
      container.replaceChildren(emptyMsg);
      return;
    }

    const list = document.createElement("ul");
    for (const item of validRequests) {
      const li = document.createElement("li");
      const label = getChoiceLabel(item.choice, choices, item.choiceLabel);
      const dateText = formatSavedDate(item.savedAt);

      const choiceSpan = document.createElement("span");
      choiceSpan.textContent = `${label} \u2014 `;

      const timeEl = document.createElement("time");
      if (typeof item.savedAt === "string" && item.savedAt.trim() !== "") {
        timeEl.setAttribute("datetime", item.savedAt);
      }
      timeEl.textContent = dateText;

      li.append(choiceSpan, timeEl);
      list.appendChild(li);
    }

    container.replaceChildren(list);
  }

  // Set up the Join form, validation, storage, success box, and saved list.
  function initJoinPage() {
    const panelEl = document.getElementById("join-panel");
    const formEl = document.getElementById("join-form");
    const nameInput = document.getElementById("join-name");
    const nameError = document.getElementById("join-name-error");
    const choiceSelect = document.getElementById("join-choice");
    const choiceError = document.getElementById("join-choice-error");
    const joinError = document.getElementById("join-error");

    if (
      !panelEl ||
      !formEl ||
      !nameInput ||
      !nameError ||
      !choiceSelect ||
      !choiceError ||
      !joinError
    ) {
      return;
    }

    const submitBtn = formEl.querySelector('button[type="submit"]');
    const choices = getJoinChoices();
    populateChoiceSelect(choiceSelect, choices);

    // Pre-fill Name if the signed-in user's name is available.
    const signedInName = getSignedInUserName();
    if (signedInName && nameInput.value.trim() === "") {
      nameInput.value = signedInName;
    }

    // Create the success message box (hidden until a save succeeds).
    const successBox = document.createElement("div");
    successBox.id = "join-success";
    successBox.className = "form-success";
    successBox.setAttribute("role", "status");
    successBox.setAttribute("aria-live", "polite");
    successBox.hidden = true;
    panelEl.insertBefore(successBox, formEl);

    // Create and render the saved requests list below the form.
    const { wrapper: savedSection, content: savedContent } = createSavedRequestsSection();
    panelEl.appendChild(savedSection);
    renderSavedRequests(savedContent, choices, signedInName);

    // Clear field and general errors as soon as the user fixes a field.
    nameInput.addEventListener("input", () => {
      setBannerMessage(joinError, "");
      if (nameInput.getAttribute("aria-invalid") === "true") {
        const check = validateName(nameInput.value);
        if (check.valid) {
          setFieldError(nameInput, nameError, "");
        }
      }
    });

    choiceSelect.addEventListener("change", () => {
      setBannerMessage(joinError, "");
      if (choiceSelect.getAttribute("aria-invalid") === "true") {
        const check = validateChoice(choiceSelect.value, choices);
        if (check.valid) {
          setFieldError(choiceSelect, choiceError, "");
        }
      }
    });

    formEl.addEventListener("submit", (event) => {
      event.preventDefault();

      setBannerMessage(joinError, "");
      setBannerMessage(successBox, "");

      const nameCheck = validateName(nameInput.value);
      const choiceCheck = validateChoice(choiceSelect.value, choices);

      setFieldError(nameInput, nameError, nameCheck.valid ? "" : nameCheck.message);
      setFieldError(choiceSelect, choiceError, choiceCheck.valid ? "" : choiceCheck.message);

      if (!nameCheck.valid) {
        nameInput.focus();
        return;
      }
      if (!choiceCheck.valid) {
        choiceSelect.focus();
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
      }

      try {
        const existing = loadSavedRequests();
        const isDuplicate = existing.some(
          (item) =>
            item &&
            typeof item.name === "string" &&
            item.name.trim().toLowerCase() === nameCheck.value.toLowerCase() &&
            item.choice === choiceCheck.value
        );

        if (isDuplicate) {
          setBannerMessage(joinError, "You have already asked to join this one.");
          return;
        }

        const chosenLabel = getChoiceLabel(choiceCheck.value, choices, "");
        const newRequest = {
          name: nameCheck.value,
          choice: choiceCheck.value,
          choiceLabel: chosenLabel,
          savedAt: new Date().toISOString()
        };

        const updated = existing.concat([newRequest]);
        const saved = saveRequestsList(updated);
        if (!saved) {
          setBannerMessage(
            joinError,
            "Could not save your join request because browser storage is unavailable."
          );
          return;
        }

        formEl.reset();
        setFieldError(nameInput, nameError, "");
        setFieldError(choiceSelect, choiceError, "");
        setBannerMessage(successBox, "Thanks, your request to join is saved.");
        renderSavedRequests(savedContent, choices, signedInName);
      } catch (_error) {
        setBannerMessage(
          joinError,
          "Could not save your join request right now. Please try again."
        );
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
        }
      }
    });
  }

  // Toggle the mobile navigation menu on narrow screens (mirrors js/debate-events_i263131.js).
  function initMobileNav() {
    if (window.UniSyncShell) {
      return;
    }

    const toggle = document.querySelector(".nav-toggle");
    const nav = document.getElementById("primary-navigation");
    if (!toggle || !nav) {
      return;
    }

    const setMenuOpen = (isOpen) => {
      nav.classList.toggle("is-open", isOpen);
      toggle.setAttribute("aria-expanded", String(isOpen));
    };

    setMenuOpen(false);

    toggle.addEventListener("click", () => {
      const currentlyOpen = toggle.getAttribute("aria-expanded") === "true";
      setMenuOpen(!currentlyOpen);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && nav.classList.contains("is-open")) {
        setMenuOpen(false);
        toggle.focus();
      }
    });

    window.addEventListener("resize", () => {
      if (window.innerWidth > 640 && nav.classList.contains("is-open")) {
        setMenuOpen(false);
      }
    });
  }

  // Allow Left/Right arrow keys to move focus between the section tabs.
  function initSectionTabsKeyboard() {
    const tabLinks = Array.from(document.querySelectorAll(".section-tabs .tab-link"));
    if (tabLinks.length === 0) {
      return;
    }

    tabLinks.forEach((link, index) => {
      link.addEventListener("keydown", (event) => {
        if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") {
          return;
        }

        event.preventDefault();
        const direction = event.key === "ArrowRight" ? 1 : -1;
        const nextIndex = (index + direction + tabLinks.length) % tabLinks.length;
        tabLinks[nextIndex].focus();
      });
    });
  }

  // Run page setup once the HTML document has loaded.
  document.addEventListener("DOMContentLoaded", () => {
    initJoinPage();
    initMobileNav();
    initSectionTabsKeyboard();
  });
})();
