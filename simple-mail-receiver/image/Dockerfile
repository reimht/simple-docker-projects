FROM docker.io/library/golang:1.26-alpine AS build
WORKDIR /src
RUN apk add --no-cache openssl
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY *.go skill.md ./
RUN CGO_ENABLED=0 go test -count=1 -timeout=90s ./... && CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /mail-receiver .
FROM build AS pipeline
RUN CGO_ENABLED=0 go test -c -o /pipeline
ENTRYPOINT ["/pipeline","-test.run=^TestPipeline$","-test.v","-test.timeout=120s"]
FROM docker.io/library/alpine:3.23
RUN apk upgrade --no-cache && apk add --no-cache ca-certificates openssl && mkdir /data && chown 1000:1000 /data
COPY --from=build /mail-receiver /usr/local/bin/mail-receiver
USER 1000:1000
ENTRYPOINT ["/usr/local/bin/mail-receiver"]
CMD ["serve"]
