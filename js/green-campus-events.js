"use strict";

const GREEN_CAMPUS_EVENTS = Object.freeze([
  {
    title: "Garden Morning",
    dateTime: "Sat, 5 Dec from 10:00 to 11:00 am",
    location: "Campus Garden",
    duration: "60 minutes",
    note: "Bring a water bottle"
  }
]);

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

function renderEventCards() {
  const container = document.getElementById("events-list");
  if (!container) {
    return;
  }

  container.innerHTML = "";

  GREEN_CAMPUS_EVENTS.forEach((eventItem) => {
    const card = document.createElement("article");
    card.className = "event-card";

    const title = document.createElement("h2");
    title.className = "event-title";
    title.textContent = eventItem.title;

    const detailsList = document.createElement("ul");
    detailsList.className = "event-meta-list";

    const dateItem = document.createElement("li");
    dateItem.className = "event-detail";
    dateItem.textContent = eventItem.dateTime;

    const locationItem = document.createElement("li");
    locationItem.className = "event-detail";
    locationItem.textContent = eventItem.location;

    const durationItem = document.createElement("li");
    const durationSpan = document.createElement("span");
    durationSpan.className = "event-duration";
    durationSpan.textContent = eventItem.duration;
    durationItem.append(durationSpan);

    const noteItem = document.createElement("li");
    noteItem.className = "event-note";
    noteItem.textContent = eventItem.note;

    detailsList.append(dateItem, locationItem, durationItem, noteItem);
    card.append(title, detailsList);
    container.append(card);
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

document.addEventListener("DOMContentLoaded", () => {
  initMobileNav();
  renderEventCards();
  initTabKeyboardNavigation();
  initStandaloneLinks();
});
