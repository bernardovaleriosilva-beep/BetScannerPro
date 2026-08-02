import "./Skeleton.css";

export default function Skeleton({
  width = "100%",
  height = "20px",
}) {
  return (
    <div
      className="ui-skeleton"
      style={{
        width,
        height,
      }}
    />
  );
}