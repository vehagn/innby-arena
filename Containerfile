# Arena and its server, on Google's distroless Node.js, whose nonroot user has no shell or
# package manager. All of it is JavaScript, WebAssembly and data, so nothing runs here and
# the layers are the same for every architecture. `just build` makes dist/ first.

# nodejs26-debian13:nonroot, by digest.
FROM gcr.io/distroless/nodejs26-debian13@sha256:98f3e55809fbef854a14bbcfc7a83e70906ff818643b60ff1c997a1c9ff49ac9
WORKDIR /arena
COPY README.md LICENCE ./
COPY dist dist
COPY page page
COPY server server
ENV PORT=8084
EXPOSE 8084
CMD ["server/serve.js"]
