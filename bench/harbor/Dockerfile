# NH-Bench base image for Harbor tasks.
#
# Build it from the committed tree, so local builds, bots and notes stay out:
#     nhsdk harbor image            (git archive HEAD | docker build -f this -)
# Each task's own Dockerfile starts FROM this image and adds the group's seeds
# (root-only) and the agent's workspace.
#
# The runtime stage carries the game binaries, the staged game data (root-only)
# and the SDK, but not the game's source, data files or docs, which hold
# everything a reference folder would: the reference arm gets the wiki
# instead, and the blind arm gets nothing.

ARG BASE=python:3.13-slim

FROM ${BASE} AS build
# A C compiler and make (skipped when the base image has them).
RUN (command -v cc && command -v make) >/dev/null || { apt-get update \
 && apt-get install -y --no-install-recommends gcc make libc6-dev \
 && rm -rf /var/lib/apt/lists/*; }
COPY . /opt/nh-sdk
WORKDIR /opt/nh-sdk
RUN pip install --no-cache-dir -e sdk \
 && NHSDK_ROOT=/opt/nh-sdk nhsdk build

FROM ${BASE}
# pkill, for the verifier to stop what the agent left running.
RUN command -v pkill >/dev/null || { apt-get update \
 && apt-get install -y --no-install-recommends procps \
 && rm -rf /var/lib/apt/lists/*; }
# Only what playing needs. repo_root() looks for win/agent and sys/unix.
COPY --from=build /opt/nh-sdk/sdk /opt/nh-sdk/sdk
COPY --from=build /opt/nh-sdk/src/nethack /opt/nh-sdk/src/nethack-agent /opt/nh-sdk/src/
COPY --from=build /opt/nh-sdk/.nhsdk/data /opt/nh-sdk/.nhsdk/data
COPY --from=build /opt/nh-sdk/CLAUDE.md /opt/nh-sdk/dat/license /opt/nh-sdk/
COPY --from=build /opt/nh-sdk/doc/nh-sdk /opt/nh-sdk/doc/nh-sdk
RUN mkdir -p /opt/nh-sdk/win/agent /opt/nh-sdk/sys/unix \
 && rm -rf /opt/nh-sdk/sdk/tests \
 && pip install --no-cache-dir -e '/opt/nh-sdk/sdk[check]' \
 && chmod 700 /opt/nh-sdk/.nhsdk \
 && useradd -m -s /bin/bash player \
 && mkdir -p /root/nhbench /run/nhbench /home/player/nh-bench /home/player/.nhsdk \
 && chmod 700 /root/nhbench && chmod 755 /run/nhbench \
 && chown -R player:player /home/player
# Root (the game host, the verifier) and the player (the agent) share these:
# the checkout, the player's state folder and the socket folder.
ENV NHSDK_ROOT=/opt/nh-sdk \
    NHSDK_STATE=/home/player/.nhsdk \
    XDG_RUNTIME_DIR=/run/nhbench
WORKDIR /home/player/nh-bench
