<?php
$db_path = __DIR__ . '/data/meowdybrain.db';
if (!is_dir(dirname($db_path))) {
    mkdir(dirname($db_path), 0755, true);
}
$db = new PDO('sqlite:' . $db_path);
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);

$notes = $db->query('SELECT content, created_at FROM notes ORDER BY created_at DESC LIMIT 5')->fetchAll(PDO::FETCH_ASSOC);
$tags = $db->query('SELECT name, description FROM tags ORDER BY name')->fetchAll(PDO::FETCH_ASSOC);
$mood = $db->query('SELECT mood FROM moods ORDER BY timestamp DESC LIMIT 1')->fetchColumn() ?: '';
?>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Welcome to Meowdy Brain</title>
</head>
<body class="<?= htmlspecialchars($mood ?: 'neutral', ENT_QUOTES, 'UTF-8') ?>">
  <div class="plaza">
    <header>
      <h1>Meowdy Brain 🧠</h1>
      <p>Today's Mood: <?= htmlspecialchars($mood ? ucfirst($mood) : 'Undetected', ENT_QUOTES, 'UTF-8') ?></p>
    </header>

    <section class="notes">
      <h2>Recent Notes</h2>
      <?php foreach ($notes as $note): ?>
        <div class="note">
          <p><?= htmlspecialchars($note['content'], ENT_QUOTES, 'UTF-8') ?></p>
          <small><?= htmlspecialchars($note['created_at'], ENT_QUOTES, 'UTF-8') ?></small>
        </div>
      <?php endforeach; ?>
    </section>

    <section class="tags">
      <h2>Explore Tags</h2>
      <ul>
        <?php foreach ($tags as $tag): ?>
          <li>
            <strong><?= htmlspecialchars($tag['name'], ENT_QUOTES, 'UTF-8') ?></strong>:
            <?= htmlspecialchars($tag['description'] ?? '', ENT_QUOTES, 'UTF-8') ?>
          </li>
        <?php endforeach; ?>
      </ul>
    </section>

    <div class="plaza-actions">
      <form action="modules/add_note.php" method="post">
        <textarea name="note_content" placeholder="What's on your mind?" required></textarea>
        <button type="submit">📝 Add Note</button>
      </form>

      <form action="modules/set_mood.php" method="post">
        <select name="mood">
          <option value="joyful">Joyful</option>
          <option value="focused">Focused</option>
          <option value="foggy">Foggy</option>
          <option value="zesty">Zesty</option>
        </select>
        <button type="submit">🌈 Set Mood</button>
      </form>

      <form action="modules/tagfilter.php" method="get">
        <input type="text" name="tags" placeholder="Tags (comma-separated)">
        <button type="submit">🔍 Filter</button>
      </form>
    </div>

    <footer>
      <p>🌐 Plaza vibes powered by Meowdy Grid</p>
    </footer>
  </div>
</body>
</html>
