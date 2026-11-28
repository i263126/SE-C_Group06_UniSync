/* =====================================================
   UniSync Home Page Script
   Handles:
   1. Checking if user is logged in (redirecting to Login if not)
   2. Showing "Hi, Name" or "Hi, Student" in the header
   3. Mobile hamburger menu toggle
   4. Creating the 4 Featured Society cards from an array
   5. Sign Out link clearing saved login and going to Login
   ===================================================== */

document.addEventListener("DOMContentLoaded", function () {
  // Key names shared with Login and Register pages
  var CURRENT_USER_KEY = "unisync_current_user";
  var LOGIN_PAGE_PATH = "pages/3126login.html";

  // Array of featured societies to display as cards
  var FEATURED_SOCIETIES = [
    { name: "Computing Society", link: "pages/computing-about.html" },
    { name: "Debate Society", link: "pages/debate-about.html" },
    { name: "Photography Society", link: "pages/photography-about.html" },
    { name: "Green Campus Society", link: "pages/green-campus.html" }
  ];

  // Read the logged-in user safely from localStorage
  function getLoggedInUser() {
    var rawUser = localStorage.getItem(CURRENT_USER_KEY);
    if (!rawUser) {
      return null;
    }

    try {
      var parsed = JSON.parse(rawUser);
      if (parsed && parsed.email) {
        return parsed;
      }
      return null;
    } catch (error) {
      return null;
    }
  }

  // -----------------------------------------------------
  // 1. Protect Home Page: Redirect if not logged in
  // -----------------------------------------------------
  var currentUser = getLoggedInUser();
  if (!currentUser) {
    window.location.href = LOGIN_PAGE_PATH;
    return;
  }

  // -----------------------------------------------------
  // 2. Show "Hi, Name" (or "Hi, Student" if no name)
  // -----------------------------------------------------
  var greetingElement = document.getElementById("user-greeting");
  if (greetingElement) {
    var savedName = currentUser.name ? currentUser.name.trim() : "";
    greetingElement.textContent = savedName !== "" ? "Hi, " + savedName : "Hi, Student";
  }

  // -----------------------------------------------------
  // 3. Mobile Hamburger Menu Toggle
  // -----------------------------------------------------
  var menuToggle = document.getElementById("menu-toggle");
  var mainNav = document.getElementById("main-nav");

  if (menuToggle && mainNav) {
    menuToggle.addEventListener("click", function () {
      var isOpen = mainNav.classList.toggle("open");
      menuToggle.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // -----------------------------------------------------
  // 4. Build the 4 Featured Society Cards from Array
  // -----------------------------------------------------
  var societiesGrid = document.getElementById("societies-grid");

  if (societiesGrid) {
    for (var i = 0; i < FEATURED_SOCIETIES.length; i++) {
      var society = FEATURED_SOCIETIES[i];

      // Create card container
      var card = document.createElement("article");
      card.className = "society-card";

      // Create society title
      var title = document.createElement("h3");
      title.className = "society-name";
      title.textContent = society.name;

      // Create "View Society" button link
      var viewLink = document.createElement("a");
      viewLink.className = "btn-primary society-btn";
      viewLink.href = society.link;
      viewLink.textContent = "View Society";

      // Add title and button inside card, then add card to grid
      card.appendChild(title);
      card.appendChild(viewLink);
      societiesGrid.appendChild(card);
    }
  }

  // -----------------------------------------------------
  // 5. Handle Sign Out Link Click
  // -----------------------------------------------------
  var signOutLink = document.getElementById("sign-out-link");
  if (signOutLink) {
    signOutLink.addEventListener("click", function (event) {
      event.preventDefault();
      localStorage.removeItem(CURRENT_USER_KEY);
      window.location.href = LOGIN_PAGE_PATH;
    });
  }
});
