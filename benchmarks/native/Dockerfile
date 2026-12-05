FROM debian:bookworm-slim

ARG LIBOQS_COMMIT=94b421ebb82405c843dba4e9aa521a56ee5a333d

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        libc6-dev \
        cmake \
        gcc \
        git \
        libssl-dev \
        make \
        ninja-build \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt
RUN git clone https://github.com/open-quantum-safe/liboqs.git \
    && cd liboqs \
    && git checkout ${LIBOQS_COMMIT} \
    && cmake -S . -B build -GNinja \
        -DBUILD_SHARED_LIBS=OFF \
        -DOQS_BUILD_ONLY_LIB=ON \
        -DOQS_ENABLE_KEM=OFF \
        -DOQS_ENABLE_SIG_STFL=OFF \
        -DCMAKE_BUILD_TYPE=Release \
    && cmake --build build --parallel 2 \
    && cmake --install build --prefix /opt/oqs

COPY native_bench.c /opt/native_bench.c
RUN gcc -O3 -std=c11 -Wall -Wextra -Wno-deprecated-declarations \
        -I/opt/oqs/include \
        -o /usr/local/bin/native_bench /opt/native_bench.c \
        /opt/oqs/lib/liboqs.a -lcrypto -lm -ldl -lpthread

ENV LD_LIBRARY_PATH=/usr/local/lib
ENTRYPOINT ["/usr/local/bin/native_bench"]
