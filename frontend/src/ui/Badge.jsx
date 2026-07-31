export default function Badge({
  children,
  variant = "neutral",
  className = "",
  ...props
}) {
  const classes = [
    "ui-badge",
    `ui-badge--${variant}`,
    className,
  ].filter(Boolean).join(" ");

  return (
    <span className={classes} {...props}>
      {children}
    </span>
  );
}
