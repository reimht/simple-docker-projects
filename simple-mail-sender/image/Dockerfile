FROM docker.io/library/golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod *.go skill.md ./
RUN CGO_ENABLED=0 go build -trimpath -ldflags='-s -w' -o /smtp-mcp .
FROM docker.io/library/alpine:3.23
RUN apk upgrade --no-cache && apk add --no-cache ca-certificates openssl
COPY --from=build /smtp-mcp /usr/local/bin/smtp-mcp
USER 65532:65532
ENTRYPOINT ["/usr/local/bin/smtp-mcp"]
