import { createServer } from "node:http";
import { randomUUID } from "node:crypto";

const users = new Map();
const tokens = new Map();
const jobs = new Map();

function respond(res, status, data) {
    res.writeHead(status, {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
    });

    res.end(JSON.stringify(data));
}

async function readBody(req) {
    const chunks = [];

    for await (const chunk of req) {
        chunks.push(chunk);
    }

    return Buffer.concat(chunks).toString("utf8");
}

function currentUser(req) {
    const token = req.headers.authorization
        ?.replace(/^Bearer /, "");

    return tokens.get(token);
}

function publicUser(user) {
    return {
        id: user.id,
        email: user.email,
        created_at: user.created_at,
    };
}

function publicJob(job) {
    return {
        id: job.id,
        question: job.question,
        status: job.status,
        created_at: job.created_at,
        updated_at: job.updated_at,
    };
}

const server = createServer(async (req, res) => {
    const path = new URL(
        req.url,
        "http://127.0.0.1:8101",
    ).pathname;

    const method = req.method;

    if (path === "/health") {
        return respond(res, 200, {
            status: "healthy",
        });
    }

    if (
        path === "/api/v1/auth/register" &&
        method === "POST"
    ) {
        const data = JSON.parse(await readBody(req));
        const email = data.email.toLowerCase();

        if (users.has(email)) {
            return respond(res, 409, {
                detail: "An account with this email already exists",
            });
        }

        const user = {
            id: randomUUID(),
            email,
            password: data.password,
            created_at: new Date().toISOString(),
        };

        users.set(email, user);

        return respond(res, 201, publicUser(user));
    }

    if (
        path === "/api/v1/auth/login" &&
        method === "POST"
    ) {
        const form = new URLSearchParams(
            await readBody(req),
        );

        const email = form.get("username")
            ?.toLowerCase();

        const user = users.get(email);

        if (
            !user ||
            user.password !== form.get("password")
        ) {
            return respond(res, 401, {
                detail: "Invalid email or password",
            });
        }

        const token = randomUUID();

        tokens.set(token, user);

        return respond(res, 200, {
            access_token: token,
            token_type: "bearer",
        });
    }

    const user = currentUser(req);

    if (!user) {
        return respond(res, 401, {
            detail: "Authentication required",
        });
    }

    if (path === "/api/v1/auth/me") {
        return respond(res, 200, publicUser(user));
    }

    if (path === "/api/v1/jobs") {
        if (method === "GET") {
            return respond(
                res,
                200,
                [...jobs.values()]
                    .filter((job) => job.user_id === user.id)
                    .reverse()
                    .map(publicJob),
            );
        }

        if (method === "POST") {
            const data = JSON.parse(
                await readBody(req),
            );

            const now = new Date().toISOString();

            const job = {
                id: randomUUID(),
                user_id: user.id,
                question: data.question,
                status: "pending",
                created_at: now,
                updated_at: now,
            };

            jobs.set(job.id, job);

            return respond(res, 201, publicJob(job));
        }
    }

    const match = path.match(
        /^\/api\/v1\/jobs\/([^/]+)(?:\/(execute|report))?$/,
    );

    if (match) {
        const [, id, action] = match;
        const job = jobs.get(id);

        if (!job || job.user_id !== user.id) {
            return respond(res, 404, {
                detail: "Research job not found",
            });
        }

        if (!action && method === "GET") {
            return respond(res, 200, publicJob(job));
        }

        if (
            action === "execute" &&
            method === "POST"
        ) {
            if (job.status !== "pending") {
                return respond(res, 409, {
                    detail: "Only pending jobs can be executed",
                });
            }

            job.status = "running";

            setTimeout(() => {
                job.status = "completed";
                job.updated_at = new Date().toISOString();
            }, 1500);

            return respond(res, 202, publicJob(job));
        }

        if (
            action === "report" &&
            method === "GET"
        ) {
            if (job.status !== "completed") {
                return respond(res, 409, {
                    detail: "Research is not completed",
                });
            }

            return respond(res, 200, {
                job_id: job.id,

                report: [
                    "# Test research report",
                    "",
                    "## Executive Summary",
                    "",
                    "This is a deterministic test report.",
                    "",
                    "## References",
                    "",
                    "[Example source](https://example.com)",
                ].join("\n"),
            });
        }
    }

    return respond(res, 404, {
        detail: "Not found",
    });
});

server.listen(8101, "127.0.0.1", () => {
    console.log("Mock backend ready on port 8101");
});