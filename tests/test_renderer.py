from dms.renderer import Renderer


def test_render_dimensions():
    renderer = Renderer(64, 32)
    result = renderer.render("Hello", "Hello")
    assert len(result.image_matrix) == 32
    assert len(result.image_matrix[0]) == 64


def test_html_sanitization_removes_script():
    renderer = Renderer(64, 32)
    sanitized, tokens = renderer.sanitize_html("<b>Hi</b><script>alert(1)</script>")
    assert "script" not in sanitized
    assert tokens


def test_wrap_long_text():
    renderer = Renderer(20, 16)
    long_text = "This is a long text"
    result = renderer.render(long_text, long_text)
    lines = result.resolved_text.split("\n")
    assert len(lines) > 1


def test_large_layout_forces_single_line():
    renderer = Renderer(64, 32)
    result = renderer.render("Line1<br>Line2", "Line1 Line2", layout="large")
    assert "\n" not in result.resolved_text


def test_large_layout_truncates_to_one_line_width():
    renderer = Renderer(64, 32)
    result = renderer.render("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", layout="large")
    assert len(result.resolved_text) < len("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
