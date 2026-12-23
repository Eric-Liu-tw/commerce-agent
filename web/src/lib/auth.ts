// 在瀏覽器執行。管理 access token，並用它呼叫 API。

export type Me = { id: number; display_name: string };

// 只放在記憶體，不放 localStorage。重新整理後會消失，再用 cookie 換一個新的。
let accessToken: string | null = null;

// 正在換發時，其他呼叫一起等同一個結果，不要重複換。
let refreshing: Promise<boolean> | null = null;

function refresh(): Promise<boolean> {
  refreshing ??= (async () => {
    const response = await fetch("/api/auth/refresh", { method: "POST" });
    if (response.status === 401) {
      accessToken = null;
      return false;
    }
    if (!response.ok) throw new Error(`換發 token 失敗：${response.status}`);
    const body: { access_token: string } = await response.json();
    accessToken = body.access_token;
    return true;
  })().finally(() => {
    refreshing = null;
  });
  return refreshing;
}

/** 呼叫需要登入的 API。access token 過期時會換一個新的，再試一次。 */
export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const send = () => {
    const headers = new Headers(init.headers);
    if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
    return fetch(path, { ...init, headers });
  };

  if (!accessToken && !(await refresh())) return new Response(null, { status: 401 });
  const response = await send();
  if (response.status !== 401) return response;
  return (await refresh()) ? send() : response;
}

/** 沒登入時回傳 null。 */
export async function getMe(): Promise<Me | null> {
  const response = await apiFetch("/api/me");
  if (response.status === 401) return null;
  if (!response.ok) throw new Error(`讀取使用者失敗：${response.status}`);
  return response.json();
}

export async function logout(): Promise<void> {
  const response = await fetch("/api/auth/logout", { method: "POST" });
  if (!response.ok) throw new Error(`登出失敗：${response.status}`);
  accessToken = null;
}
