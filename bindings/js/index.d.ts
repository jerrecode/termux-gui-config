export interface Snapshot {
  schema_version: 1;
  palette: string;
  icon_pack: string;
  font: string;
  colors: Record<string,string>;
  font_resource: { requested: string; effective: string; available: boolean; resolved_path: string | null; native_effective: string; native_custom_font_supported: boolean };
  filetypes: Record<string,string[]>;
  requested: Record<string,string>;
  provenance: Record<string,string>;
  diagnostics: string[];
}
export const MAX_SNAPSHOT_BYTES: number;
export function decode(raw: string | Buffer): Snapshot;
export function resolve(appId?: string, options?: {timeout?: number; signal?: AbortSignal}): Promise<Snapshot>;
export function matchesType(s: Snapshot, filename: string, category: string): boolean;
