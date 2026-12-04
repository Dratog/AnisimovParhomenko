FROM golang:1.24@sha256:d2d2bc1c84f7e60d7d2438a3836ae7d0c847f4888464e7ec9ba3a1339a1ee804 AS build
WORKDIR /src
COPY . .
RUN GOMAXPROCS=2 CGO_ENABLED=0 go build -p 2 -o /minio .
FROM scratch
COPY --from=build /minio /usr/local/bin/minio
COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
COPY LICENSE /LICENSE
ENTRYPOINT ["/usr/local/bin/minio"]
