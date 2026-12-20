import type { ComponentProps } from "react";
import ColleaguesModal from "./ColleaguesModal";

type Props = Omit<ComponentProps<typeof ColleaguesModal>, "onContinue">;

export default function AddColleagueModal(props: Props) {
     if (!props.isOpen) return null;

     return <ColleaguesModal {...props} />;
}
