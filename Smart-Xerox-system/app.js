// Simple in-memory storage of jobs for demo
const state = {
  loggedInUser: null,
  queue: [],
  history: [],
};

document.addEventListener("DOMContentLoaded", () => {
  const loginForm = document.getElementById("loginForm");
  const jobForm = document.getElementById("jobForm");
  const xeroxSection = document.getElementById("xerox");
  const loginSection = document.getElementById("login");
  const queueTableBody = document.querySelector("#queueTable tbody");
  const historyTableBody = document.querySelector("#historyTable tbody");

  loginForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value.trim();

    if (!username || !password) {
      alert("Please enter username and password.");
      return;
    }

    // Demo login: accept any non-empty credentials
    state.loggedInUser = username;
    loginSection.classList.add("hidden");
    xeroxSection.classList.remove("hidden");
    alert(`Welcome, ${username}! You can now upload your documents.`);
  });

  jobForm.addEventListener("submit", (e) => {
    e.preventDefault();
    if (!state.loggedInUser) {
      alert("Please login first.");
      return;
    }

    const fileInput = document.getElementById("document");
    const copies = parseInt(document.getElementById("copies").value, 10);
    const copyType = document.getElementById("copyType").value;
    const session = document.querySelector('input[name="session"]:checked').value;

    if (!fileInput.files.length) {
      alert("Please select a document.");
      return;
    }

    const file = fileInput.files[0];
    const job = {
      id: Date.now(),
      user: state.loggedInUser,
      documentName: file.name,
      copies,
      copyType,
      session,
      status: "pending",
      createdAt: new Date(),
    };

    state.queue.push(job);
    renderQueue(queueTableBody);
    jobForm.reset();
    // Keep session default as morning
    document.querySelector('input[name="session"][value="morning"]').checked = true;
  });

  function renderQueue(tbody) {
    tbody.innerHTML = "";
    state.queue.forEach((job) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${job.documentName}</td>
        <td>${job.copies}</td>
        <td>${formatCopyType(job.copyType)}</td>
        <td>${capitalize(job.session)}</td>
        <td><span class="status-pill pending">Pending</span></td>
      `;
      tbody.appendChild(tr);
    });
  }

  // For demo, auto-complete jobs after some time
  setInterval(() => {
    if (state.queue.length === 0) return;
    const job = state.queue.shift();
    job.status = "completed";
    state.history.push(job);
    renderQueue(queueTableBody);
    renderHistory(historyTableBody);
  }, 15000); // every 15 seconds

  function renderHistory(tbody) {
    tbody.innerHTML = "";
    state.history.forEach((job) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${job.documentName}</td>
        <td>${job.copies}</td>
        <td>${formatCopyType(job.copyType)}</td>
        <td>${capitalize(job.session)}</td>
        <td>${job.createdAt.toLocaleString()}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  function formatCopyType(type) {
    switch (type) {
      case "black-white":
        return "Black & White";
      case "color":
        return "Color";
      case "duplex":
        return "Duplex";
      default:
        return type;
    }
  }

  function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
  }
});

