"use strict";

const JOIN_REQUEST_KEY = "greenCampusJoinRequest";
const JOINED_SOCIETIES_KEY = "joinedSocieties";
const SOCIETY_ID = "green-campus";
const ALLOWED_ACTIVITIES = ["Help in the garden", "Join clean-ups"];

function showStorageNote() {
  const note = document.getElementById("storage-note");
  if (note) {
    note.hidden = false;
  }
}

function readStorageJSON(key, fallback) {
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) {
      return fallback;
    }
    return JSON.parse(raw);
  } catch (error) {
    showStorageNote();
    return fallback;
  }
}

function writeStorageJSON(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch (error) {
    showStorageNote();
    return false;
  }
}

function initMobileNav() {
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.getElementById("primary-nav");

  if (!toggle || !nav) {
    return;
  }

  function setMenuOpen(isOpen) {
    nav.classList.toggle("is-open", isOpen);
    toggle.setAttribute("aria-expanded", String(isOpen));
  }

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

function initTabKeyboardNavigation() {
  const tabItems = Array.from(document.querySelectorAll(".tabs-bar .tab-btn"));
  if (tabItems.length === 0) {
    return;
  }

  tabItems.forEach((item, index) => {
    item.addEventListener("keydown", (event) => {
      let nextIndex = null;
      if (event.key === "ArrowRight") {
        nextIndex = (index + 1) % tabItems.length;
      } else if (event.key === "ArrowLeft") {
        nextIndex = (index - 1 + tabItems.length) % tabItems.length;
      } else if (event.key === "Home") {
        nextIndex = 0;
      } else if (event.key === "End") {
        nextIndex = tabItems.length - 1;
      }

      if (nextIndex !== null) {
        event.preventDefault();
        tabItems[nextIndex].focus();
      }
    });
  });
}

function initStandaloneLinks() {
  const placeholderLinks = document.querySelectorAll('a[href="#"]');
  placeholderLinks.forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
    });
  });
}

function setFieldError(inputEl, errorEl, message) {
  const hasError = Boolean(message);
  inputEl.setAttribute("aria-invalid", String(hasError));
  errorEl.textContent = message || "";
  errorEl.hidden = !hasError;
}

function validateName(value) {
  const trimmed = value.trim();
  if (!trimmed) {
    return "Please enter your name.";
  }
  if (trimmed.length < 2) {
    return "Name must be at least 2 characters long.";
  }
  if (!/[A-Za-z]/.test(trimmed) || !/^[A-Za-z\s.'-]+$/.test(trimmed)) {
    return "Please enter a valid name using letters, spaces, hyphens, or apostrophes.";
  }
  return "";
}

function validateActivity(value) {
  if (!value || !ALLOWED_ACTIVITIES.includes(value)) {
    return "Please choose either Help in the garden or Join clean-ups.";
  }
  return "";
}

function showConfirmation(savedRequest) {
  const box = document.getElementById("join-confirmation");
  const textEl = document.getElementById("confirmation-text");
  if (!box || !textEl) {
    return;
  }

  if (
    savedRequest &&
    typeof savedRequest === "object" &&
    savedRequest.name &&
    savedRequest.activity
  ) {
    textEl.textContent =
      `Join request saved for ${savedRequest.name} (${savedRequest.activity}).`;
    box.hidden = false;
  } else {
    box.hidden = true;
    textEl.textContent = "";
  }
}

function syncJoinedSocieties() {
  const existing = readStorageJSON(JOINED_SOCIETIES_KEY, []);
  const list = Array.isArray(existing) ? existing : [];
  if (!list.includes(SOCIETY_ID)) {
    list.push(SOCIETY_ID);
    writeStorageJSON(JOINED_SOCIETIES_KEY, list);
  }
}

function initJoinForm() {
  const form = document.getElementById("join-form");
  const nameInput = document.getElementById("join-name");
  const activitySelect = document.getElementById("join-activity");
  const nameError = document.getElementById("error-join-name");
  const activityError = document.getElementById("error-join-activity");

  if (!form || !nameInput || !activitySelect || !nameError || !activityError) {
    return;
  }

  // Restore saved join request from localStorage on page load
  const saved = readStorageJSON(JOIN_REQUEST_KEY, null);
  if (saved && typeof saved === "object" && saved.name && saved.activity) {
    nameInput.value = saved.name;
    if (ALLOWED_ACTIVITIES.includes(saved.activity)) {
      activitySelect.value = saved.activity;
    }
    showConfirmation(saved);
  }

  nameInput.addEventListener("input", () => {
    if (nameInput.getAttribute("aria-invalid") === "true") {
      setFieldError(nameInput, nameError, validateName(nameInput.value));
    }
  });

  activitySelect.addEventListener("change", () => {
    if (activitySelect.getAttribute("aria-invalid") === "true") {
      setFieldError(activitySelect, activityError, validateActivity(activitySelect.value));
    }
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();

    const nameErrMsg = validateName(nameInput.value);
    const activityErrMsg = validateActivity(activitySelect.value);

    setFieldError(nameInput, nameError, nameErrMsg);
    setFieldError(activitySelect, activityError, activityErrMsg);

    if (nameErrMsg) {
      nameInput.focus();
      return;
    }
    if (activityErrMsg) {
      activitySelect.focus();
      return;
    }

    const requestPayload = {
      name: nameInput.value.trim(),
      activity: activitySelect.value,
      savedAt: new Date().toISOString()
    };

    const stored = writeStorageJSON(JOIN_REQUEST_KEY, requestPayload);
    if (stored) {
      syncJoinedSocieties();
    }
    showConfirmation(requestPayload);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initMobileNav();
  initTabKeyboardNavigation();
  initStandaloneLinks();
  initJoinForm();
});
