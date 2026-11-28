/* =====================================================
   UniSync Shared Header Shell Script
   Synchronizes mobile menu toggle and logged-in greeting
   across all pages to match index.html.
   ===================================================== */
(function () {
  "use strict";

  var CURRENT_USER_KEY = "unisync_current_user";

  function getLoggedInUser() {
    try {
      var raw = window.localStorage.getItem(CURRENT_USER_KEY);
      if (!raw) {
        return null;
      }
      var parsed = JSON.parse(raw);
      return parsed && parsed.email ? parsed : null;
    } catch (_err) {
      return null;
    }
  }

  function initSharedHeaderNav() {
    var menuToggle = document.getElementById("menu-toggle");
    var mainNav = document.getElementById("main-nav");

    if (menuToggle && mainNav) {
      menuToggle.addEventListener("click", function () {
        var isOpen = mainNav.classList.toggle("open");
        menuToggle.setAttribute("aria-expanded", String(isOpen));
      });

      document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && mainNav.classList.contains("open")) {
          mainNav.classList.remove("open");
          menuToggle.setAttribute("aria-expanded", "false");
          menuToggle.focus();
        }
      });

      window.addEventListener("resize", function () {
        if (window.innerWidth > 768 && mainNav.classList.contains("open")) {
          mainNav.classList.remove("open");
          menuToggle.setAttribute("aria-expanded", "false");
        }
      });
    }

    var currentUser = getLoggedInUser();
    var navList = mainNav ? mainNav.querySelector(".nav-list") : null;
    if (!currentUser || !navList) {
      return;
    }

    var loginLink = navList.querySelector('a[href$="3126login.html"]');
    var registerLink = navList.querySelector('a[href$="3126register.html"]');
    if (!loginLink || !registerLink) {
      return;
    }

    var savedName = currentUser.name ? String(currentUser.name).trim() : "";
    var greetingItem = loginLink.parentElement;
    var greetingSpan = document.createElement("span");
    greetingSpan.id = "user-greeting";
    greetingSpan.className = "nav-greeting";
    greetingSpan.textContent = savedName !== "" ? "Hi, " + savedName : "Hi, Student";
    if (greetingItem) {
      greetingItem.replaceChildren(greetingSpan);
    }

    var signOutLink = document.createElement("a");
    signOutLink.href = "3126login.html";
    signOutLink.id = "sign-out-link";
    signOutLink.className = "nav-link nav-signout-btn";
    signOutLink.textContent = "Sign Out";
    signOutLink.addEventListener("click", function (event) {
      event.preventDefault();
      try {
        window.localStorage.removeItem(CURRENT_USER_KEY);
      } catch (_err) {
        // Ignore storage errors on sign out
      }
      window.location.href = "3126login.html";
    });

    var signOutItem = registerLink.parentElement;
    if (signOutItem) {
      signOutItem.replaceChildren(signOutLink);
    }
  }

  window.UniSyncShell = Object.freeze({
    init: initSharedHeaderNav
  });

  document.addEventListener("DOMContentLoaded", initSharedHeaderNav);
})();
