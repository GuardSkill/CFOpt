import checker from "./_worker.js";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method !== "GET" || url.pathname !== "/check") {
      return new Response("Not found", { status: 404 });
    }
    if (!env.CFOPT_KEY || request.headers.get("Authorization") !== "Bearer " + env.CFOPT_KEY) {
      return new Response("Unauthorized", { status: 401 });
    }
    const response = await checker.fetch(new Request(url), {});
    const result = new Response(response.body, response);
    result.headers.set("Cache-Control", "private, no-store");
    return result;
  }
};
