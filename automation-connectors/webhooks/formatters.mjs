export function toSlackBlockPayload(envelope) {
  const summary =
    envelope?.data?.summary || `UAVComply event: ${envelope?.event || "unknown"}`;
  return {
    text: summary,
    blocks: [
      {
        type: "header",
        text: { type: "plain_text", text: `UAVComply · ${envelope?.event || "event"}` },
      },
      {
        type: "section",
        text: { type: "mrkdwn", text: summary },
      },
    ],
  };
}
