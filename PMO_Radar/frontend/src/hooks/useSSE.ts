import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";

export function useSSE() {
  const qc = useQueryClient();
  useEffect(() => {
    const es = new EventSource("/events");
    es.onmessage = (e) => {
      try {
        const payload = JSON.parse(e.data);
        if (payload.type === "kpi_update") {
          qc.invalidateQueries();
        }
      } catch { /* keepalive comment */ }
    };
    return () => es.close();
  }, [qc]);
}
