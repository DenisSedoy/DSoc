<?php
declare(strict_types=1);

session_start([
    'use_strict_mode' => 1,
    'cookie_httponly' => true,
    'cookie_secure' => !empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off',
    'cookie_samesite' => 'Lax',
]);
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

if (empty($_SESSION['register_csrf'])) {
    $_SESSION['register_csrf'] = bin2hex(random_bytes(32));
}
$flash = $_SESSION['register_flash'] ?? [];
unset($_SESSION['register_flash']);
$errors = $flash['errors'] ?? [];
$name = $flash['name'] ?? '';
$success = $flash['success'] ?? false;
$csrf = $_SESSION['register_csrf'];
session_write_close();

function e(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}
?>
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Регистрация — Калькулятор</title>
    <style>
        * { box-sizing: border-box; }
        body { margin: 0; min-height: 100vh; display: grid; place-items: center;
            padding: 24px; background: #f0f4f8; color: #17283b;
            font: 16px/1.5 system-ui, sans-serif; }
        main { width: min(100%, 440px); background: white; padding: 32px;
            border: 1px solid #dce5ef; border-radius: 16px;
            box-shadow: 0 12px 35px #17283b12; }
        .brand { color: #345b87; font-size: 14px; font-weight: 700; }
        h1 { margin: 6px 0 8px; line-height: 1.2; font-size: 30px; }
        p { margin: 0 0 20px; color: #506174; }
        label { display: block; font-weight: 600; margin: 16px 0 6px; }
        input:not([type=hidden]) { display: block; width: 100%; padding: 12px;
            font: inherit; border: 1px solid #8799ac; border-radius: 8px; }
        input[aria-invalid=true] { border-color: #b42318; }
        input:focus, button:focus-visible, a:focus-visible { outline: 3px solid #8db9ed;
            outline-offset: 2px; }
        small { display: block; margin-top: 5px; color: #506174; }
        .error { color: #a51d16; font-size: 14px; margin: 5px 0 0; }
        .notice { padding: 12px; border-radius: 8px; margin: 16px 0; }
        .notice.error { background: #fff1f0; border: 1px solid #f3b9b5; }
        .success { background: #ebf8ef; color: #17643b; border: 1px solid #9ed5b4; }
        button { width: 100%; margin-top: 24px; padding: 13px; border: 0;
            border-radius: 8px; background: #225d9e; color: white; font: inherit;
            font-weight: 700; cursor: pointer; }
        button:hover { background: #194879; }
        a { color: #225d9e; } .login { margin: 20px 0 0; text-align: center; }
    </style>
</head>
<body>
<main>
    <div class="brand">Калькулятор</div>
    <h1>Регистрация</h1>
    <?php if ($success): ?>
        <div class="notice success" role="status">Вы успешно зарегистрировались!</div>
        <?php if (!is_file(__DIR__ . '/login.php')): ?>
            <p>Ваш аккаунт создан.</p>
        <?php endif; ?>
    <?php else: ?>
        <p>Создайте аккаунт, чтобы пользоваться приложением.</p>
        <?php if (isset($errors['general'])): ?>
            <div class="notice error" role="alert"><?= e($errors['general']) ?></div>
        <?php endif; ?>
        <form action="register_service.php" method="post">
            <input type="hidden" name="csrf_token" value="<?= e($csrf) ?>">

            <label for="name">Имя пользователя</label>
            <input id="name" name="name" type="text" autocomplete="username"
                   required minlength="3" maxlength="32" value="<?= e($name) ?>"
                   aria-describedby="name-help<?= isset($errors['name']) ? ' name-error' : '' ?>"
                   aria-invalid="<?= isset($errors['name']) ? 'true' : 'false' ?>">
            <small id="name-help">От 3 до 32 символов: буквы, цифры, точка, дефис или подчёркивание.</small>
            <?php if (isset($errors['name'])): ?>
                <div class="error" id="name-error" role="alert"><?= e($errors['name']) ?></div>
            <?php endif; ?>

            <label for="password">Пароль</label>
            <input id="password" name="password" type="password" autocomplete="new-password"
                   required minlength="8" maxlength="72"
                   aria-describedby="password-help<?= isset($errors['password']) ? ' password-error' : '' ?>"
                   aria-invalid="<?= isset($errors['password']) ? 'true' : 'false' ?>">
            <small id="password-help">Не менее 8 символов, не более 72 байт. Используйте надёжный пароль.</small>
            <?php if (isset($errors['password'])): ?>
                <div class="error" id="password-error" role="alert"><?= e($errors['password']) ?></div>
            <?php endif; ?>

            <label for="password_confirm">Повторите пароль</label>
            <input id="password_confirm" name="password_confirm" type="password"
                   autocomplete="new-password" required minlength="8" maxlength="72"
                   aria-invalid="<?= isset($errors['password_confirm']) ? 'true' : 'false' ?>"
                   <?= isset($errors['password_confirm']) ? 'aria-describedby="confirm-error"' : '' ?>>
            <?php if (isset($errors['password_confirm'])): ?>
                <div class="error" id="confirm-error" role="alert"><?= e($errors['password_confirm']) ?></div>
            <?php endif; ?>
            <button type="submit">Зарегистрироваться</button>
        </form>
    <?php endif; ?>
    <?php if (is_file(__DIR__ . '/login.php')): ?>
        <p class="login"><?= $success ? '' : 'Уже есть аккаунт? ' ?><a href="login.php">Войти</a></p>
    <?php endif; ?>
</main>
</body>
</html>
