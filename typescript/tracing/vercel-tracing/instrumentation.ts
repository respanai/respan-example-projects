import { registerOTel } from "@vercel/otel";
import { RespanExporter } from "@respan/exporter-vercel";

export function register() {
  console.log(
    "registering instrumentation, api key",
    process.env.RESPAN_API_KEY?.slice(0, 4) + "..."
  );
  registerOTel({
    serviceName: "next-app",
    traceExporter: new RespanExporter({
      apiKey: process.env.RESPAN_API_KEY?.split(" ")[0],
      debug: true,
    }),
  });
}
