// Display-only emphasis. Verification and access control are handled by the API.
export function CitedName({ value, other }: { value: string; other?: string }) {
  if (other === undefined || value === other) return <>{value}</>;
  const words = value.split(/(\s+)/);
  const peer = other.split(/(\s+)/);
  let first = 0;
  let end = words.length;
  let peerEnd = peer.length;
  while (first < end && first < peerEnd && words[first] === peer[first])
    first++;
  while (
    end > first &&
    peerEnd > first &&
    words[end - 1] === peer[peerEnd - 1]
  ) {
    end--;
    peerEnd--;
  }
  const middle = words.slice(first, end).join("");
  return (
    <>
      {words.slice(0, first).join("")}
      {middle && <mark className="cited-change">{middle}</mark>}
      {words.slice(end).join("")}
    </>
  );
}
