"use strict";
// Endereço da API: local durante o desenvolvimento, Render em produção.
window.API_URL = ["localhost", "127.0.0.1"].includes(location.hostname)
  ? "http://127.0.0.1:8000"
  : "https://ats-analyzer-api-20dd.onrender.com";
