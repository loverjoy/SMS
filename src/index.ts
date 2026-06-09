import { Container, getContainer } from "@cloudflare/containers";

export class GhanaSmsContainer extends Container {
  defaultPort = 8080;
  sleepAfter = "10m";
}

interface Env {
  GHANA_SMS: DurableObjectNamespace<GhanaSmsContainer>;
  SECRET_KEY: string;
  DATABASE_URL: string;
  REDIS_URL?: string;
  SCHOOL_NAME?: string;
  SCHOOL_MOTTO?: string;
  SCHOOL_ADDRESS?: string;
  SCHOOL_PHONE?: string;
  AUTO_MIGRATE?: string;
  SEED_DEMO_DATA?: string;
  SHOW_DEMO_CREDENTIALS?: string;
}

function containerEnv(env: Env): Record<string, string> {
  const vars: Record<string, string> = {
    BEHIND_PROXY: "1",
    AUTO_MIGRATE: env.AUTO_MIGRATE ?? "true",
    SEED_DEMO_DATA: env.SEED_DEMO_DATA ?? "false",
    SHOW_DEMO_CREDENTIALS: env.SHOW_DEMO_CREDENTIALS ?? "false",
    SECRET_KEY: env.SECRET_KEY,
    DATABASE_URL: env.DATABASE_URL,
  };

  if (env.REDIS_URL) vars.REDIS_URL = env.REDIS_URL;
  if (env.SCHOOL_NAME) vars.SCHOOL_NAME = env.SCHOOL_NAME;
  if (env.SCHOOL_MOTTO) vars.SCHOOL_MOTTO = env.SCHOOL_MOTTO;
  if (env.SCHOOL_ADDRESS) vars.SCHOOL_ADDRESS = env.SCHOOL_ADDRESS;
  if (env.SCHOOL_PHONE) vars.SCHOOL_PHONE = env.SCHOOL_PHONE;

  return vars;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const container = getContainer(env.GHANA_SMS, "production");

    await container.startAndWaitForPorts({
      startOptions: {
        envVars: containerEnv(env),
      },
    });

    return container.fetch(request);
  },
};
