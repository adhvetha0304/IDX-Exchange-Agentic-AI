export function createHandler(request, allowedSender) {
    return async (event, ctx) => {
        if (ctx.channelId !== "whatsapp") {
            return { handled: false };
        }

        if (event.isGroup !== false ||
            ctx.accountId !== "default" ||
            ctx.senderId !== allowedSender ||
            ctx.conversationId !== allowedSender) {
            return { handled: true };
        }

        const message = event.content;

        if (typeof message !== "string" ||
            message.trim().length < 1 ||
            message.length > 500) {
            return {
                handled: true,
                text: "Please send a message between 1 and 500 characters."
            };
        }

        try {
            const response = await request(message.trim());

            if (typeof response !== "string" ||
                response.length < 1 ||
                response.length > 4000) {
                throw new Error("Invalid response");
            }

            return { handled: true, text: response };
        } catch {
            return {
                handled: true,
                text: "The real estate assistant is temporarily unavailable."
            };
        }
    };
}
