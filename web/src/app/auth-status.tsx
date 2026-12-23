"use client";

import { useEffect, useState } from "react";
import { getMe, logout, type Me } from "@/lib/auth";

type State = { status: "loading" | "error" | "guest" } | { status: "user"; me: Me };

export function AuthStatus() {
  const [state, setState] = useState<State>({ status: "loading" });

  useEffect(() => {
    let ignore = false;
    getMe()
      .then((me) => {
        if (!ignore) setState(me ? { status: "user", me } : { status: "guest" });
      })
      .catch(() => {
        if (!ignore) setState({ status: "error" });
      });
    return () => {
      ignore = true;
    };
  }, []);

  async function handleLogout() {
    try {
      await logout();
      setState({ status: "guest" });
    } catch {
      setState({ status: "error" });
    }
  }

  switch (state.status) {
    case "loading":
      return <p>檢查登入狀態中…</p>;
    case "error":
      return <p role="alert">連不上後端，請稍後重新整理。</p>;
    case "guest":
      // 用一般的連結，因為要離開網站到 Google，不是換頁。
      return (
        <p>
          <a className="button" href="/api/auth/google/login">
            使用 Google 登入
          </a>
        </p>
      );
    case "user":
      return (
        <p>
          你好，{state.me.display_name}{" "}
          <button className="button" onClick={handleLogout}>
            登出
          </button>
        </p>
      );
  }
}
