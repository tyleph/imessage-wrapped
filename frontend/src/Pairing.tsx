import React, { useEffect, useState } from "react";
import { api } from "./api";

export function PhoneGate({ children }: { children: React.ReactNode }) {
  const [status, S] = useState("checking"),
    [code, C] = useState("");
  useEffect(() => {
    let live = true,
      timer: number;
    const ticket = location.hash.slice(1);
    if (ticket) history.replaceState(null, "", "/");
    async function check() {
      try {
        const state = await api<string>("status");
        if (live) {
          S(state);
          timer = window.setTimeout(check, state === "connected" ? 4000 : 1500);
        }
      } catch {
        if (live) S("offline");
      }
    }
    async function start() {
      if (ticket) {
        try {
          C(await api<string>("claim", "POST", ticket));
        } catch {
          S("idle");
          return;
        }
      }
      check();
    }
    start();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, []);
  return status === "connected" ? (
    children
  ) : (
    <main className="py-12">
      <h2>Left on Read</h2>
      {status === "waiting" ? (
        <>
          <p>Approve this code on your Mac</p>
          <h2>{code}</h2>
        </>
      ) : (
        <p>
          {status === "checking"
            ? "Connecting…"
            : "Reconnect to your Mac and scan a fresh QR code in Settings."}
        </p>
      )}
    </main>
  );
}
export function Pairing({ phone }: { phone: boolean }) {
  const [state, S] = useState({ state: "idle", code: "" }),
    [qr, Q] = useState(""),
    [err, E] = useState("");
  useEffect(() => {
    if (phone) return;
    async function poll() {
      try {
        S(await api("status"));
      } catch {
        E("Connection lost. Reload to retry.");
      }
    }
    poll();
    const timer = setInterval(poll, 1500);
    return () => clearInterval(timer);
  }, []);
  async function change(action: string) {
    try {
      E("");
      if (action === "invite") Q(await api("invite", "POST"));
      else await api(action, "POST", state.code);
      if (phone) location.reload();
      else S(await api("status"));
    } catch {
      E("Pairing failed. Request another code.");
    }
  }
  return (
    <section>
      <h2>iPhone pairing</h2>
      {!phone && (
        <>
          {state.state === "idle" && (
            <button className="primary mt-4" onClick={() => change("invite")}>
              Pair iPhone
            </button>
          )}
          {state.state === "invited" && qr && (
            <>
              <p>
                Scan within two minutes on the same Wi-Fi. Never bypass
                certificate warnings.
              </p>
              <img alt="Private pairing code" src={qr} width="220" />
            </>
          )}
          {state.state === "waiting" && (
            <>
              <p>
                Only approve if this exact number appears on your phone. It
                grants access to all saved years and their replays.
              </p>
              <h2>{state.code}</h2>
              <button className="primary" onClick={() => change("approve")}>
                Allow phone
              </button>
            </>
          )}
        </>
      )}
      {(phone || state.state === "connected") && (
        <p>
          Connected · access expires after 15 minutes without data requests.
        </p>
      )}
      {(phone || state.state !== "idle") && (
        <button className="soft mt-4" onClick={() => change("disconnect")}>
          Disconnect
        </button>
      )}
      {err && <p>{err}</p>}
    </section>
  );
}
