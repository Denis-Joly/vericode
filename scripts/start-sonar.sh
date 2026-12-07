#!/usr/bin/env bash
set -eu
: "${JAVA_HOME:?Set JAVA_HOME to your JDK 21 directory}"
case "$(uname -s)" in
    Darwin) platform=macosx-universal-64 ;;
    Linux) platform=linux-x86-64 ;;
    *) echo "Use the Community Build ZIP launcher for your platform." >&2; exit 2 ;;
esac
export SONAR_JAVA_PATH="$JAVA_HOME/bin/java"
export SONAR_WEB_HOST=127.0.0.1 SONAR_WEB_PORT=19876 SONAR_SEARCH_HOST=127.0.0.1
export SONAR_TELEMETRY_ENABLE=false
exec ".local/sonarqube-26.12.0.136340/bin/$platform/sonar.sh" console
