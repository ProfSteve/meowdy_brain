<?php
$db = new PDO('sqlite:' . __DIR__ . '/../data/meowdybrain.db');
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);

$rawTags = isset($_GET['tags']) ? explode(',', (string)$_GET['tags']) : [];
$tags = array_values(array_filter(array_map('trim', $rawTags)));

if (count($tags) > 0) {
    $placeholders = implode(',', array_fill(0, count($tags), '?'));
    $stmt = $db->prepare("
        SELECT notes.content, notes.created_at
        FROM notes
        JOIN note_tags ON notes.id = note_tags.note_id
        JOIN tags ON tags.id = note_tags.tag_id
        WHERE tags.name IN ($placeholders)
        GROUP BY notes.id
        HAVING COUNT(DISTINCT tags.name) = ?
    ");
    $stmt->execute([...$tags, count($tags)]);
    $results = $stmt->fetchAll(PDO::FETCH_ASSOC);
} else {
    $results = [];
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Filtered Notes – Meowdy Brain</title>
</head>
<body>
  <div class="tag-combo">
    <h2>Filtered Notes</h2>
    <p><a href="../index.php">Back to Meowdy Brain</a></p>
    <?php foreach ($results as $note): ?>
      <div class="note">
        <p><?= htmlspecialchars($note['content'], ENT_QUOTES, 'UTF-8') ?></p>
        <small><?= htmlspecialchars($note['created_at'], ENT_QUOTES, 'UTF-8') ?></small>
      </div>
    <?php endforeach; ?>
  </div>
</body>
</html>
