FROM debian:trixie-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends g++ cmake make pkg-config libgrpc++-dev libprotobuf-dev protobuf-compiler protobuf-compiler-grpc libsqlite3-dev
COPY proto /proto
COPY agent /src
RUN cmake -S /src -B /build -DPROTO_DIR=/proto -DCMAKE_BUILD_TYPE=Release && cmake --build /build -j4

FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgrpc++1.51t64 libprotobuf32t64 libsqlite3-0 && rm -rf /var/lib/apt/lists/*
COPY --from=build /build/edge-agent /usr/local/bin/edge-agent
CMD ["edge-agent"]
