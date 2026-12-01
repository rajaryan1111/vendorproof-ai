// Fixed, fictional exhibits. No user input, timestamps, or private workspace files.
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const target = process.argv[2]
  ? pathToFileURL(resolve(process.argv[2]) + "/")
  : new URL("../public/demo/packet/", import.meta.url);
mkdirSync(target, { recursive: true });
const ascii = (text) => Buffer.from(text, "ascii");
function stream(dictionary, bytes) {
  return Buffer.concat([
    ascii(`<< ${dictionary} /Length ${bytes.length} >>\nstream\n`),
    bytes,
    ascii("\nendstream"),
  ]);
}
function exhibit(name, contents, resources, assets) {
  // PDF 1.4, one page. Record byte offsets for its cross-reference table.
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 520 590] /Resources << ${resources} >> /Contents 4 0 R >>`,
    stream("", ascii(contents)),
    ...assets,
  ];
  const chunks = [ascii("%PDF-1.4\n")];
  const offsets = ["0000000000 65535 f "];
  let size = chunks[0].length;
  for (const [index, object] of objects.entries()) {
    offsets.push(String(size).padStart(10, "0") + " 00000 n ");
    const chunk = Buffer.concat([
      ascii(`${index + 1} 0 obj\n`),
      Buffer.isBuffer(object) ? object : ascii(object),
      ascii("\nendobj\n"),
    ]);
    chunks.push(chunk);
    size += chunk.length;
  }
  chunks.push(
    ascii(
      `xref\n0 ${offsets.length}\n${offsets.join("\n")}\ntrailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${size}\n%%EOF\n`,
    ),
  );
  writeFileSync(new URL(name + ".pdf", target), Buffer.concat(chunks));
}

function line(y, text, size, font = "F1", x = 44) {
  return `BT /${font} ${size} Tf ${x} ${590 - y} Td (${text}) Tj ET`;
}
for (const name of ["registration", "original", "corrected", "pending"]) {
  const bank = name !== "registration";
  const holder =
    name === "pending"
      ? "TBC"
      : name === "original"
        ? "Orchid Metal Trading Ltd"
        : "Orchid Metal Works Ltd";
  const page = [
    "0.10 0.18 0.16 rg 0.10 0.18 0.16 RG",
    line(54, "VENDORPROOF   /   FICTIONAL SUPPLIER FILE", 10, "F2"),
    "44 515 m 476 515 l S",
    line(
      146,
      bank ? "Bank verification letter" : "Company registration certificate",
      26,
      "F3",
    ),
    line(205, (bank ? "Account holder: " : "Legal name: ") + holder, 16, "F2"),
    line(
      240,
      bank
        ? "Bank name: Sample Clearing Bank"
        : "Issuing authority: Sample Registry",
      13,
    ),
    line(355, "Issued for the VendorProof supplier review exercise.", 12),
    line(375, "Names and records in this packet are fictional.", 12),
    "44 75 m 476 75 l S",
    line(543, "DEMONSTRATION COPY", 10, "F2"),
    line(543, "1 / 1", 10, "F1", 445),
  ].join("\n");
  exhibit(
    name,
    page,
    "/Font << /F1 5 0 R /F2 6 0 R /F3 7 0 R >>",
    ["Helvetica", "Helvetica-Bold", "Times-Roman"].map(
      (font) => `<< /Type /Font /Subtype /Type1 /BaseFont /${font} >>`,
    ),
  );
}
const scan = readFileSync(new URL("./sample-letter.jpg", import.meta.url));
exhibit(
  "scan",
  "q 520 0 0 590 0 0 cm /Scan Do Q",
  "/XObject << /Scan 5 0 R >>",
  [
    stream(
      "/Type /XObject /Subtype /Image /Width 1040 /Height 1180 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode",
      scan,
    ),
  ],
);
