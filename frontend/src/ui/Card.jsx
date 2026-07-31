export default function Card({
  children,
  className = "",
  interactive = false,
  as: Component = "section",
  ...props
}) {
  const classes = [
    "ui-card",
    interactive ? "ui-card--interactive" : "",
    className,
  ].filter(Boolean).join(" ");

  return (
    <Component className={classes} {...props}>
      {children}
    </Component>
  );
}

export function CardHeader({ children, className = "", ...props }) {
  return (
    <div className={`ui-card__header ${className}`.trim()} {...props}>
      {children}
    </div>
  );
}

export function CardBody({ children, className = "", ...props }) {
  return (
    <div className={`ui-card__body ${className}`.trim()} {...props}>
      {children}
    </div>
  );
}

export function CardFooter({ children, className = "", ...props }) {
  return (
    <div className={`ui-card__footer ${className}`.trim()} {...props}>
      {children}
    </div>
  );
}
