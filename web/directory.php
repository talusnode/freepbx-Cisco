<?php
// Cisco IP phone directory, built live from FreePBX.
// Extensions: Applications > Extensions (display name).
// Extra entries: Admin > Contact Manager, groups "Phone Directory" (People list)
// and "Fun Line" (Fun Line list).
// Read-only. Copy to /var/www/html/cisco/directory.php on the PBX.
header("Content-Type: text/xml; charset=utf-8");
$conf = file_get_contents("/etc/freepbx.conf");
function cfg($k, $c) { return preg_match("/\\\$amp_conf\[[\"\x27]".$k."[\"\x27]\]\s*=\s*[\"\x27]([^\"\x27]*)[\"\x27]/", $c, $m) ? $m[1] : null; }
$host = cfg("AMPDBHOST", $conf) ?: "localhost";
$name = cfg("AMPDBNAME", $conf) ?: "asterisk";
$x = function ($s) { return htmlspecialchars($s, ENT_XML1 | ENT_NOQUOTES, "UTF-8"); };
$people = []; $fun = [];
try {
  $db = new PDO("mysql:host=$host;dbname=$name;charset=utf8", cfg("AMPDBUSER", $conf), cfg("AMPDBPASS", $conf));
  $db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
  foreach ($db->query("SELECT extension, name FROM users ORDER BY CAST(extension AS UNSIGNED), extension") as $r)
    $people[] = [$r["name"] !== "" ? $r["name"] : $r["extension"], $r["extension"]];
  $q = "SELECT g.name AS grp, e.displayname, e.fname, e.lname, n.number FROM contactmanager_groups g
        JOIN contactmanager_group_entries e ON e.groupid = g.id
        JOIN contactmanager_entry_numbers n ON n.entryid = e.id
        WHERE g.name IN (\x27Phone Directory\x27, \x27Fun Line\x27)
        ORDER BY e.id, n.id";
  foreach ($db->query($q) as $r) {
    $n = trim($r["displayname"]) !== "" ? $r["displayname"] : trim($r["fname"]." ".$r["lname"]);
    $row = [$n !== "" ? $n : $r["number"], $r["number"]];
    if ($r["grp"] === "Fun Line") $fun[] = $row; else $people[] = $row;
  }
} catch (Exception $e) { /* fall through with what we have */ }
// The phone merges a CiscoIPPhoneMenu from directoryURL into its Directories menu
// (next to Missed/Received/Placed). A plain directory there is ignored, so the
// top level is a menu and ?list=people / ?list=fun return the actual lists.
// Links use the address the phone itself asked for: home phones use the LAN IP,
// remote houses the Tailscale IP. Never hardcode the PBX address here.
$lists = ["people" => ["Family Hotline", $people], "fun" => ["Fun Line", $fun]];
$want = $_GET["list"] ?? "";
if ($want === "1") $want = "people"; // old link
if (!isset($lists[$want])) {
  $base = "http://".$_SERVER["SERVER_ADDR"]."/cisco/directory.php";
  echo "<CiscoIPPhoneMenu>\n<Title>Directories</Title>\n<Prompt>Select a directory</Prompt>\n";
  foreach ($lists as $k => $l)
    echo "<MenuItem><Name>".$x($l[0])."</Name><URL>".$base."?list=".$k."</URL></MenuItem>\n";
  echo "</CiscoIPPhoneMenu>\n";
  exit;
}
echo "<CiscoIPPhoneDirectory>\n<Title>".$x($lists[$want][0])."</Title>\n<Prompt>Select and press Dial</Prompt>\n";
foreach (array_slice($lists[$want][1], 0, 32) as $e)
  echo "<DirectoryEntry><Name>".$x(mb_substr($e[0], 0, 32))."</Name><Telephone>".$x($e[1])."</Telephone></DirectoryEntry>\n";
echo "</CiscoIPPhoneDirectory>\n";
