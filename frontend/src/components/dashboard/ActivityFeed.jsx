import { useNotification } from "../../context/NotificationContext";
import ActivityItem from "./ActivityItem";

export default function ActivityFeed() {
  const { activity } = useNotification();

  return (
    <section className="activity-feed">
      <div className="activity-feed__header">
        <div>
          <span>Tempo real</span>
          <h2>Atividade do sistema</h2>
        </div>

        <small>
          {activity.length} evento(s)
        </small>
      </div>

      {activity.length === 0 ? (
        <div className="activity-feed__empty">
          Nenhuma atividade recebida nesta sessão.
        </div>
      ) : (
        <div className="activity-feed__list">
          {activity.map((item) => (
            <ActivityItem
              key={item.id}
              activity={item}
            />
          ))}
        </div>
      )}
    </section>
  );
}