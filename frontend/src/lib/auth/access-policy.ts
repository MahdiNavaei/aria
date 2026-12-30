// Navigation reflects server authorization; it is not an authorization boundary.
const adminRoots = ["/analytics", "/artifacts", "/inspector"];
const adminSettings = new Set(["automation", "trust", "data", "advanced"]);

export function canViewWorkspaceRoute(pathname: string, isAdmin: boolean): boolean {
  return isAdmin || !adminRoots.some((root) => pathname === root || pathname.startsWith(`${root}/`));
}

export function canViewSettingsTab(tab: string, isAdmin: boolean): boolean {
  return isAdmin || !adminSettings.has(tab);
}
