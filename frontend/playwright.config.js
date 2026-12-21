export default {
  testDir: "../tests/e2e",
  workers: 1,
  use: { baseURL: "http://127.0.0.1:8765", channel: "chrome" },
  webServer: {
    command: "cd .. && ${PYTHON:-.venv/bin/python} run.py",
    url: "http://127.0.0.1:8765",
  },
};
