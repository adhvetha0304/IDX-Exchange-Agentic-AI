import http from "node:http";

export function createTransport(token) {
    if (typeof token !== "string" || !/^[a-f0-9]{64}$/.test(token)) {
        throw new Error("Invalid bridge token");
    }

    return message => new Promise((resolve, reject) => {
        const body = JSON.stringify({ message });

        const req = http.request({
            hostname: "127.0.0.1",
            port: 18795,
            path: "/api/chat",
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Content-Length": Buffer.byteLength(body),
                "Authorization": "Bearer " + token
            }
        }, res => {
            let data = "";

            res.setEncoding("utf8");

            res.on("data", chunk => {
                data += chunk;
                if (data.length > 32768) {
                    req.destroy(new Error("Response too large"));
                }
            });

            res.on("error", reject);

            res.on("end", () => {
                try {
                    if (res.statusCode !== 200) {
                        throw new Error("Backend rejected request");
                    }

                    const result = JSON.parse(data);

                    if (typeof result.response !== "string" ||
                        result.response.length > 4000 ||
                        result.sent !== false) {
                        throw new Error("Invalid backend response");
                    }

                    resolve(result.response);
                } catch (error) {
                    reject(error);
                }
            });
        });

        req.setTimeout(360000, () => {
            req.destroy(new Error("Backend timeout"));
        });

        req.on("error", reject);
        req.end(body);
    });
}
