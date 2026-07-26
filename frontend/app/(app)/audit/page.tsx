"use client";

import { useState } from "react";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { EmptyState, ErrorState, LoadingRows } from "@/components/data-state";
import { PaginationBar, pageMetaFrom, pageOffset } from "@/components/pagination";
import { useApi, useSettings } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { formatDate } from "@/lib/utils";

export default function AuditPage() {
  const api = useApi();
  const { token } = useSettings();
  const [page, setPage] = useState(1);
  const [limit, setLimit] = useState(25);
  const logs = useFetch(
    () => api.listAudit({ limit, offset: pageOffset(page, limit) }),
    [page, limit],
  );

  async function exportCsv() {
    try {
      const res = await fetch(api.auditExportUrl(), {
        headers: { Authorization: `Bearer ${token ?? ""}` },
      });
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "audit_log.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Export failed");
    }
  }

  return (
    <div>
      <PageHeader
        title="Audit Log"
        description="Append-only record of state-changing actions. SOC2/GDPR-friendly."
        actions={
          <Button variant="outline" onClick={exportCsv}>
            <Download className="h-4 w-4" /> Export CSV
          </Button>
        }
      />

      <Card>
        <CardContent className="p-0">
          {logs.loading ? (
            <div className="p-5">
              <LoadingRows />
            </div>
          ) : logs.error ? (
            <div className="p-5">
              <ErrorState message={logs.error} onRetry={logs.reload} />
            </div>
          ) : (logs.data?.items.length ?? 0) === 0 ? (
            <div className="p-5">
              <EmptyState title="No audit entries yet" description="Actions like creating policies will appear here." />
            </div>
          ) : (
            <>
              <Table>
                <THead>
                  <TR>
                    <TH>Action</TH>
                    <TH>Resource</TH>
                    <TH>Actor</TH>
                    <TH>When</TH>
                  </TR>
                </THead>
                <TBody>
                  {logs.data!.items.map((l) => (
                    <TR key={l.id}>
                      <TD>
                        <Badge variant="secondary">{l.action}</Badge>
                      </TD>
                      <TD className="font-mono text-xs">
                        {l.resource_type}
                        {l.resource_id ? `/${l.resource_id.slice(0, 12)}…` : ""}
                      </TD>
                      <TD className="text-xs">{l.actor_email}</TD>
                      <TD className="text-xs text-muted-foreground">{formatDate(l.created_at)}</TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
              {logs.data && (
                <PaginationBar
                  page={pageMetaFrom(logs.data)}
                  onPageChange={setPage}
                  onLimitChange={(next) => {
                    setLimit(next);
                    setPage(1);
                  }}
                />
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
