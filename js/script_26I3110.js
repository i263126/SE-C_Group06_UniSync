(() => {
  "use strict";

  const COMPUTING_EVENT = Object.freeze({
    title: "Code Together",
    dateTime: "Tue, 1 Dec · 4:00–5:00 pm",
    location: "IT Lab 2",
    duration: "60 minutes",
    note: "Bring a laptop if you have one."
  });

  const JOIN_STORAGE_KEY = "unisync.computing.joinRequest";
  const VALID_JOIN_ACTIVITIES = new Set([
    "Learn to code",
    "Try a small project"
  ]);

  window.UniSyncComputing = Object.freeze({
    event: COMPUTING_EVENT
  });

  const initMobileNav = () => {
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
  };

  const renderEventDetails = (container) => {
    const fieldMap = {
      title: COMPUTING_EVENT.title,
      dateTime: COMPUTING_EVENT.dateTime,
      location: COMPUTING_EVENT.location,
      duration: COMPUTING_EVENT.duration,
      note: COMPUTING_EVENT.note
    };

    Object.entries(fieldMap).forEach(([field, value]) => {
      const target = container.querySelector(`[data-event-field="${field}"]`);
      if (target) {
        target.textContent = value;
      }
    });
  };

  const initMeetingDisclosure = () => {
    const disclosure = document.getElementById("next-meeting-disclosure");
    if (!disclosure) {
      return;
    }

    renderEventDetails(disclosure);

    // Keep expanded on page load while letting the user collapse/expand it natively.
    disclosure.open = true;
  };

  const initEventCards = () => {
    const eventCards = document.querySelectorAll("[data-computing-event]");
    eventCards.forEach((card) => {
      renderEventDetails(card);
    });
  };

  const initSectionTabsKeyboard = () => {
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
  };

  const setFieldError = (control, errorElement, message) => {
    errorElement.textContent = message;

    if (message) {
      control.setAttribute("aria-invalid", "true");

      if (errorElement.id) {
        const describedBy = (control.getAttribute("aria-describedby") || "")
          .split(/\s+/)
          .filter(Boolean);
        if (!describedBy.includes(errorElement.id)) {
          describedBy.push(errorElement.id);
          control.setAttribute("aria-describedby", describedBy.join(" "));
        }
      }
    } else {
      control.removeAttribute("aria-invalid");
    }
  };

  const buildConfirmationPanel = (activity) => {
    const panel = document.createElement("section");
    panel.className = "panel";
    panel.setAttribute("aria-labelledby", "join-confirmation-heading");

    const header = document.createElement("div");
    header.className = "panel-header";

    const heading = document.createElement("h2");
    heading.id = "join-confirmation-heading";
    heading.className = "panel-title";
    heading.tabIndex = -1;
    heading.textContent = "Join request saved";
    header.appendChild(heading);

    const body = document.createElement("div");
    body.className = "panel-body";

    const summary = document.createElement("p");
    summary.className = "lead-copy";
    summary.textContent = `Computing Society \u00b7 ${activity}`;

    const actions = document.createElement("div");
    actions.className = "panel-actions";

    const backLink = document.createElement("a");
    backLink.className = "btn btn-primary";
    backLink.href = "computing-about.html";
    backLink.textContent = "Back to society";
    actions.appendChild(backLink);

    body.appendChild(summary);
    body.appendChild(actions);
    panel.appendChild(header);
    panel.appendChild(body);

    return { panel, heading };
  };

  const initJoinForm = () => {
    const form = document.getElementById("computing-join-form");
    if (!form) {
      return;
    }

    const nameInput = document.getElementById("join-name");
    const activitySelect = document.getElementById("join-interest");
    const nameError = document.getElementById("join-name-error");
    const activityError = document.getElementById("join-interest-error");

    if (!nameInput || !activitySelect || !nameError || !activityError) {
      return;
    }

    form.noValidate = true;

    const getStorageBanner = () => document.getElementById("join-form-status");

    const clearStorageError = () => {
      const banner = getStorageBanner();
      if (banner) {
        banner.remove();
      }
    };

    const showStorageError = (message) => {
      let banner = getStorageBanner();
      if (!banner) {
        banner = document.createElement("p");
        banner.id = "join-form-status";
        banner.className = "status-banner status-banner--error";
        banner.setAttribute("role", "alert");
        const actions = form.querySelector(".panel-actions");
        if (actions) {
          form.insertBefore(banner, actions);
        } else {
          form.appendChild(banner);
        }
      }
      banner.textContent = message;
    };

    nameInput.addEventListener("input", () => {
      if (nameInput.getAttribute("aria-invalid") === "true" && nameInput.value.trim() !== "") {
        setFieldError(nameInput, nameError, "");
      }
      clearStorageError();
    });

    activitySelect.addEventListener("change", () => {
      if (
        activitySelect.getAttribute("aria-invalid") === "true" &&
        VALID_JOIN_ACTIVITIES.has(activitySelect.value)
      ) {
        setFieldError(activitySelect, activityError, "");
      }
      clearStorageError();
    });

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      clearStorageError();

      const trimmedName = nameInput.value.trim();
      const selectedActivity = activitySelect.value;

      const nameMessage = trimmedName === "" ? "Enter your name." : "";
      const activityMessage = VALID_JOIN_ACTIVITIES.has(selectedActivity)
        ? ""
        : "Choose one activity.";

      setFieldError(nameInput, nameError, nameMessage);
      setFieldError(activitySelect, activityError, activityMessage);

      if (nameMessage || activityMessage) {
        const firstInvalidField = nameMessage ? nameInput : activitySelect;
        firstInvalidField.focus();
        return;
      }

      try {
        const joinRequest = {
          name: trimmedName,
          activity: selectedActivity,
          society: "Computing Society"
        };
        window.localStorage.setItem(JOIN_STORAGE_KEY, JSON.stringify(joinRequest));
      } catch (_error) {
        showStorageError("Could not save your join request because browser storage is unavailable. Please try again.");
        return;
      }

      const { panel, heading } = buildConfirmationPanel(selectedActivity);
      const currentPanel = form.closest(".panel");
      if (currentPanel) {
        currentPanel.replaceWith(panel);
      } else {
        form.replaceWith(panel);
      }
      heading.focus();
    });
  };

  document.addEventListener("DOMContentLoaded", () => {
    initMobileNav();
    initMeetingDisclosure();
    initEventCards();
    initSectionTabsKeyboard();
    initJoinForm();
  });
})();
