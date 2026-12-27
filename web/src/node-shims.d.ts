// Deklarasi minimal untuk API Node yang dipakai tes (tanpa @types/node).
declare module "node:fs" {
  export function readFileSync(path: string, encoding: "utf-8"): string;
  export function existsSync(path: string): boolean;
}

declare module "node:path" {
  export function resolve(...paths: string[]): string;
}

interface ImportMeta {
  readonly dirname: string;
}
