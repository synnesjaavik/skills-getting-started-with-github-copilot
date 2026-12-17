const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

class Element {
  constructor() {
    this.children = [];
    this.listeners = {};
    this.value = "";
    this.classList = { add() {}, remove() {} };
  }

  set innerHTML(value) {
    this.html = value;
    this.children = [];
  }

  get options() {
    return this.children;
  }

  appendChild(child) {
    this.children.push(child);
  }

  replaceChildren(...children) {
    this.children = children;
  }

  addEventListener(event, callback) {
    this.listeners[event] = callback;
  }

  setAttribute() {}
  reset() {}
}

function setup() {
  const elements = Object.fromEntries(
    ["activities-list", "activity", "signup-form", "message", "email"].map(
      (id) => [id, new Element()]
    )
  );
  elements.activity.appendChild(new Element());
  const pendingGets = [];
  const errors = [];
  let initialize;

  vm.runInNewContext(
    fs.readFileSync(path.join(__dirname, "../src/static/app.js"), "utf8"),
    {
      document: {
        getElementById: (id) => elements[id],
        createElement: () => new Element(),
        addEventListener: (event, callback) => { initialize = callback; },
      },
      fetch: async (url, options) => {
        if (options?.method === "POST") {
          return { ok: true, json: async () => ({ message: "Signed up" }) };
        }
        return new Promise((resolve) => pendingGets.push(resolve));
      },
      console: { error: (...args) => errors.push(args) },
      setTimeout() {},
      clearTimeout() {},
    }
  );
  initialize();
  elements.email.value = "new@example.edu";
  elements.activity.value = "Chess Club";
  return { elements, pendingGets, errors };
}

function respond(resolve, participants) {
  resolve({
    ok: true,
    json: async () => ({
      "Chess Club": {
        description: "Chess",
        schedule: "Friday",
        max_participants: 12,
        participants,
      },
    }),
  });
}

const flush = () => new Promise((resolve) => setImmediate(resolve));

function assertUpdated(elements) {
  const card = elements["activities-list"].children[0];
  const section = card.children[0];
  assert.equal(section.children[0].textContent, "Participants (1)");
  assert.equal(section.children[1].children[0].children[0].textContent, "new@example.edu");
  assert.match(card.html, /11 spots left/);
  assert.equal(elements.activity.options.length, 2);
}

test("signup refreshes participants and availability without a page reload", async () => {
  const { elements, pendingGets } = setup();
  respond(pendingGets[0], []);
  await flush();
  const signup = elements["signup-form"].listeners.submit({ preventDefault() {} });
  await flush();
  respond(pendingGets[1], ["new@example.edu"]);
  await signup;
  assertUpdated(elements);
});

test("a late initial response cannot overwrite the signup refresh", async () => {
  const { elements, pendingGets } = setup();
  const signup = elements["signup-form"].listeners.submit({ preventDefault() {} });
  await flush();
  respond(pendingGets[1], ["new@example.edu"]);
  await signup;
  respond(pendingGets[0], []);
  await flush();
  assertUpdated(elements);
});

test("a late initial failure cannot replace the refreshed cards", async () => {
  const { elements, pendingGets, errors } = setup();
  const signup = elements["signup-form"].listeners.submit({ preventDefault() {} });
  await flush();
  respond(pendingGets[1], ["new@example.edu"]);
  await signup;
  pendingGets[0]({ ok: false, status: 500 });
  await flush();
  assertUpdated(elements);
  assert.equal(errors.length, 1);
});
