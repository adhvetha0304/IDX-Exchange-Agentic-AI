import { createHandler } from "./bridge.mjs";
import { createTransport } from "./transport.mjs";

export default {
    id: "idx-real-estate",
    register(api) {
        const sender = api.pluginConfig?.allowedSender;

        if (typeof sender !== "string" ||
            !/^\+\d{10,15}$/.test(sender)) {
            throw new Error("Invalid allowed sender");
        }

        const request = createTransport(process.env.IDX_BRIDGE_TOKEN);

        api.on("before_dispatch", createHandler(request, sender));
    }
};
