import type {
  AdminConfig,
  AdminLoggedIn,
  AdminUser,
  Agent,
  AgentRisk,
  AiStatus,
  AnalyticsSummary,
  AuditLog,
  AuthConfig,
  CheckoutDetail,
  CheckoutPaid,
  PlatformAnalytics,
  Comment,
  LoginCodeRequested,
  LoginVerified,
  PlatformOverview,
  PlatformSettings,
  PlatformUser,
  PlatformUserCreated,
  SessionUser,
  IntegrationsStatus,
  JudgePreview,
  Member,
  NotificationChannel,
  Page,
  Plan,
  Policy,
  PolicyTemplate,
  PolicyVersion,
  PurgeAuditResult,
  ReplayResult,
  Role,
  RotateKeyResponse,
  Run,
  SdkInfo,
  TimeseriesPoint,
  Usage,
  CheckoutSession,
  WorkspaceInvite,
  Verdict,
  ViolationByType,
  Workspace,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export interface PolicyTestResult {
  passed: boolean;
  violation_count: number;
  verdicts: Verdict[];
}

export interface ListParams {
  limit?: number;
  offset?: number;
  search?: string;
  [key: string]: string | number | boolean | undefined;
}

function listQuery(params: ListParams = {}): string {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== "") q.set(k, String(v));
  });
  const qs = q.toString();
  return qs ? `?${qs}` : "";
}

/**
 * @param credential One of: a dashboard session token (`ags_…`) from the email-code
 *   login, a platform console token (`agp_…`) from the password login, or an API key
 *   (`agk_…`) for scripts. Session tokens of either kind go in `Authorization`, keys in
 *   `X-API-Key`. Pass null for the unauthenticated login endpoints.
 */
export function createApi(apiUrl: string, credential: string | null) {
  const base = apiUrl.replace(/\/$/, "");

  function authHeaders(): Record<string, string> {
    if (!credential) return {};
    const isSessionToken =
      credential.startsWith("ags_") || credential.startsWith("agp_");
    return isSessionToken
      ? { Authorization: `Bearer ${credential}` }
      : { "X-API-Key": credential };
  }

  async function req<T>(method: string, path: string, body?: unknown): Promise<T> {
    let res: Response;
    try {
      res = await fetch(`${base}${path}`, {
        method,
        headers: {
          "Content-Type": "application/json",
          ...authHeaders(),
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
        cache: "no-store",
      });
    } catch (e) {
      throw new ApiError(0, `Cannot reach API at ${base}. Is the backend running?`);
    }
    if (!res.ok) {
      let message = res.statusText;
      try {
        const data = await res.json();
        message = data?.error?.message ?? message;
      } catch {
        /* ignore */
      }
      throw new ApiError(res.status, message);
    }
    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  }

  return {
    base,
    // health / auth
    health: () => req<{ status: string; version: string }>("GET", "/health"),
    ready: () => req<{ status: string }>("GET", "/ready"),
    integrations: () => req<IntegrationsStatus>("GET", "/integrations"),
    me: () => req<SessionUser>("GET", "/auth/me"),
    rotateApiKey: () => req<RotateKeyResponse>("POST", "/auth/rotate-key"),

    // SDK
    sdkInfo: () => req<SdkInfo>("GET", "/sdk/info"),
    /**
     * Fetched as a blob rather than linked with an `<a href>`: the download is
     * authenticated, and a plain link would either drop the auth header or force the
     * session token into a URL, where it would land in browser history and server logs.
     */
    downloadSdk: async (): Promise<{ blob: Blob; filename: string }> => {
      const res = await fetch(`${base}/sdk/download`, {
        headers: authHeaders(),
        cache: "no-store",
      });
      if (!res.ok) {
        throw new ApiError(res.status, `Could not download the SDK (${res.status})`);
      }
      const disposition = res.headers.get("Content-Disposition") ?? "";
      const match = /filename="([^"]+)"/.exec(disposition);
      return { blob: await res.blob(), filename: match?.[1] ?? "agentguard.tar.gz" };
    },

    // login (no credential required)
    authConfig: () => req<AuthConfig>("GET", "/auth/config"),
    requestLoginCode: (email: string) =>
      req<LoginCodeRequested>("POST", "/auth/login/request", { email }),
    verifyLoginCode: (email: string, code: string) =>
      req<LoginVerified>("POST", "/auth/login/verify", { email, code }),
    logout: () => req<{ revoked: boolean }>("POST", "/auth/logout"),

    // agents
    listAgents: (params: ListParams = {}) => req<Page<Agent>>("GET", `/agents${listQuery(params)}`),
    createAgent: (b: { name: string; framework?: string | null; description?: string | null }) =>
      req<Agent>("POST", "/agents", b),

    // runs
    listRuns: (params: ListParams = {}) => req<Page<Run>>("GET", `/runs${listQuery(params)}`),
    getRun: (id: string) => req<Run>("GET", `/runs/${id}`),
    runEvaluations: (id: string) => req<Verdict[]>("GET", `/runs/${id}/evaluations`),
    listComments: (id: string, params: ListParams = {}) =>
      req<Page<Comment>>("GET", `/runs/${id}/comments${listQuery(params)}`),
    addComment: (id: string, bodyText: string) =>
      req<Comment>("POST", `/runs/${id}/comments`, { body: bodyText }),

    // policies
    listPolicies: (params: ListParams = {}) => req<Page<Policy>>("GET", `/policies${listQuery(params)}`),
    createPolicy: (b: Record<string, unknown>) => req<Policy>("POST", "/policies", b),
    updatePolicy: (id: string, b: Record<string, unknown>) =>
      req<Policy>("PATCH", `/policies/${id}`, b),
    deletePolicy: (id: string) => req<{ detail: string }>("DELETE", `/policies/${id}`),
    testPolicies: (b: Record<string, unknown>) =>
      req<PolicyTestResult>("POST", "/policies/test", b),
    listTemplates: () => req<PolicyTemplate[]>("GET", "/policies/templates"),
    createFromTemplate: (b: { template_id: string; name?: string; agent_id?: string | null }) =>
      req<Policy>("POST", "/policies/from-template", b),
    policyVersions: (id: string) => req<PolicyVersion[]>("GET", `/policies/${id}/versions`),

    // replay
    replay: (b: {
      run_id: string;
      new_model?: string | null;
      modifications?: Record<string, unknown>;
      regenerate?: boolean;
    }) => req<ReplayResult>("POST", "/replay", b),

    // ai
    aiStatus: () => req<AiStatus>("GET", "/ai/status"),
    judgePreview: (b: {
      rule?: string;
      content: string;
      tools?: string;
      model?: string;
      min_confidence?: number;
    }) => req<JudgePreview>("POST", "/ai/judge", b),

    // analytics
    analyticsSummary: () => req<AnalyticsSummary>("GET", "/analytics/summary"),
    timeseries: (days = 14) => req<TimeseriesPoint[]>("GET", `/analytics/timeseries?days=${days}`),
    violationsByType: () => req<ViolationByType[]>("GET", "/analytics/violations-by-type"),
    agentRisk: () => req<AgentRisk[]>("GET", "/analytics/agent-risk"),

    // notifications
    listChannels: (params: ListParams = {}) =>
      req<Page<NotificationChannel>>("GET", `/notifications/channels${listQuery(params)}`),
    createChannel: (b: Record<string, unknown>) =>
      req<NotificationChannel>("POST", "/notifications/channels", b),
    testChannel: (id: string) =>
      req<{ detail: string }>("POST", `/notifications/channels/${id}/test`),
    deleteChannel: (id: string) =>
      req<{ detail: string }>("DELETE", `/notifications/channels/${id}`),

    // audit
    listAudit: (params: ListParams = {}) => req<Page<AuditLog>>("GET", `/audit${listQuery(params)}`),
    auditExportUrl: () => `${base}/audit/export`,

    // workspace / team
    workspace: () => req<Workspace>("GET", "/workspace"),
    updateWorkspace: (b: {
      name?: string;
      audit_retention_days?: number;
      policy_mode?: "enforce" | "monitor";
    }) => req<Workspace>("PATCH", "/workspace", b),
    members: () => req<Member[]>("GET", "/workspace/members"),
    roles: () => req<Role[]>("GET", "/workspace/roles"),
    listInvites: () => req<WorkspaceInvite[]>("GET", "/workspace/invites"),
    createInvite: (b: { email: string; role?: string }) =>
      req<WorkspaceInvite>("POST", "/workspace/invites", b),
    acceptInvite: (token: string) =>
      req<{ status: string; role: string; workspace_id: string }>("POST", "/workspace/invites/accept", {
        token,
      }),
    purgeAudit: () => req<PurgeAuditResult>("POST", "/workspace/audit/purge"),

    // billing
    plans: () => req<Plan[]>("GET", "/billing/plans"),
    usage: () => req<Usage>("GET", "/billing/usage"),
    checkout: (planId = "pro") =>
      req<CheckoutSession>("POST", "/billing/checkout", { plan_id: planId }),
    getCheckout: (id: string) => req<CheckoutDetail>("GET", `/billing/checkout/${id}`),
    payCheckout: (id: string) =>
      req<CheckoutPaid>("POST", `/billing/checkout/${id}/complete`),
    cancelCheckout: (id: string) =>
      req<{ cancelled: boolean; status: string }>("POST", `/billing/checkout/${id}/cancel`),
    downgradeToFree: () =>
      req<{ plan: string; previous_plan: string }>("POST", "/billing/downgrade"),

    // admin
    adminStats: () =>
      req<{
        version: string;
        user_email: string;
        agents: number;
        policies: number;
        runs: number;
        violations: number;
        audit_entries: number;
        notification_channels: number;
        risk_score: number;
        total_cost_usd: number;
        violations_today: number;
      }>("GET", "/admin/stats"),

    // platform console sign-in (its own credential, separate from the dashboard)
    adminConfig: () => req<AdminConfig>("GET", "/platform/auth/config"),
    adminLogin: (email: string, password: string) =>
      req<AdminLoggedIn>("POST", "/platform/auth/login", { email, password }),
    adminMe: () => req<AdminUser>("GET", "/platform/auth/me"),
    adminLogout: () => req<{ revoked: boolean }>("POST", "/platform/auth/logout"),
    adminChangePassword: (currentPassword: string, newPassword: string) =>
      req<AdminUser>("POST", "/platform/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      }),
    setAdminPassword: (userId: string, password: string) =>
      req<{ message: string }>("POST", `/platform/users/${userId}/password`, { password }),

    // platform console data
    platformAnalytics: (days = 30) =>
      req<PlatformAnalytics>("GET", `/platform/analytics${listQuery({ days })}`),
    platformOverview: () => req<PlatformOverview>("GET", "/platform/overview"),
    setDevMode: (devMode: boolean) =>
      req<PlatformSettings>("PATCH", "/platform/settings", { dev_mode: devMode }),
    setSignupAllowed: (allowSignup: boolean) =>
      req<PlatformSettings>("PATCH", "/platform/settings", { allow_signup: allowSignup }),
    platformUsers: (q = "") => req<PlatformUser[]>("GET", `/platform/users${listQuery({ q })}`),
    createPlatformUser: (b: {
      email: string;
      full_name?: string;
      plan?: string;
      role?: string;
      is_superuser?: boolean;
    }) => req<PlatformUserCreated>("POST", "/platform/users", b),
    updatePlatformUser: (
      id: string,
      b: {
        plan?: string;
        role?: string;
        is_active?: boolean;
        is_superuser?: boolean;
        full_name?: string;
      },
    ) => req<PlatformUser>("PATCH", `/platform/users/${id}`, b),
    rotatePlatformUserKey: (id: string) =>
      req<RotateKeyResponse>("POST", `/platform/users/${id}/rotate-key`),
    deletePlatformUser: (id: string) => req<void>("DELETE", `/platform/users/${id}`),
  };
}

export type Api = ReturnType<typeof createApi>;
