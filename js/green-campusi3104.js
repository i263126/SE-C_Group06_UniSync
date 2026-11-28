"use strict";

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

function activateTab(selectedTab, moveFocus) {
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));

  tabs.forEach((tab) => {
    const isSelected = tab === selectedTab;
    tab.setAttribute("aria-selected", String(isSelected));
    tab.classList.toggle("is-active", isSelected);
    tab.tabIndex = isSelected ? 0 : -1;

    const panelId = tab.getAttribute("aria-controls");
    const panel = document.getElementById(panelId);
    if (panel) {
      panel.hidden = !isSelected;
      if (isSelected) {
        // Re-trigger smooth CSS fade-in on tab switch
        panel.style.animation = "none";
        void panel.offsetWidth;
        panel.style.animation = "";
      }
    }
  });

  if (moveFocus) {
    selectedTab.focus();
  }
}

function initTabs() {
  const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
  if (tabs.length === 0) {
    return;
  }

  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => {
      activateTab(tab, false);
    });

    tab.addEventListener("keydown", (event) => {
      let nextIndex = null;
      if (event.key === "ArrowRight") {
        nextIndex = (index + 1) % tabs.length;
      } else if (event.key === "ArrowLeft") {
        nextIndex = (index - 1 + tabs.length) % tabs.length;
      } else if (event.key === "Home") {
        nextIndex = 0;
      } else if (event.key === "End") {
        nextIndex = tabs.length - 1;
      }

      if (nextIndex !== null) {
        event.preventDefault();
        activateTab(tabs[nextIndex], true);
      }
    });
  });

  const seeEventsBtn = document.getElementById("see-events-btn");
  const eventsTab = document.getElementById("tab-events");
  if (seeEventsBtn && eventsTab) {
    seeEventsBtn.addEventListener("click", () => {
      activateTab(eventsTab, true);
    });
  }
}

function initStandaloneLinks() {
  const placeholderLinks = document.querySelectorAll('a[href="#"]');
  placeholderLinks.forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
    });
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initMobileNav();
  initTabs();
  initStandaloneLinks();
});
